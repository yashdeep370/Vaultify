import datetime
import random
import string
import secrets
import threading
import time
import pyotp
import hashlib
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Security, Request, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app import models, schemas, security
from app.config import settings
from app.database import get_db
from app.ratelimit import check_rate_limit
from app.utils import utcnow

router = APIRouter(prefix="/auth", tags=["Authentication"])
security_bearer = HTTPBearer(auto_error=False)

# Only rewrite users.last_active when it is at least this stale, so we don't
# issue a DB write on every authenticated request.
LAST_ACTIVE_REFRESH_SECONDS = 60

def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security_bearer),
) -> models.User:
    # Accept either a Bearer token (API clients, tests) or the httpOnly
    # session cookie set for the browser client.
    token = credentials.credentials if credentials else request.cookies.get(settings.COOKIE_NAME)
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise unauthorized

    email, token_version = security.decode_access_token(token)
    if not email:
        raise unauthorized

    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    # Tokens issued before the last password reset carry an older version
    if (user.token_version or 0) != token_version:
        raise unauthorized

    # Update user activity timestamp (throttled)
    now = utcnow()
    if user.last_active is None or (now - user.last_active).total_seconds() > LAST_ACTIVE_REFRESH_SECONDS:
        user.last_active = now
        db.commit()
    return user

# Helper to log actions
def log_activity(db: Session, user_id: int, action: str):
    db_log = models.ActivityLog(user_id=user_id, action=action)
    db.add(db_log)
    db.commit()

def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "Unknown"

def _set_session_cookie(response: Response, token: str) -> None:
    samesite = settings.COOKIE_SAMESITE.lower()
    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.ENV == "production" or samesite == "none",
        samesite=samesite,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

def _issue_session(response: Response, user: models.User) -> str:
    token = security.create_access_token(subject=user.email, token_version=user.token_version or 0)
    _set_session_cookie(response, token)
    return token

@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: schemas.UserCreate, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(f"register:{_client_ip(request)}", max_attempts=10, window_seconds=900)

    # Check if user already exists
    existing_user = db.query(models.User).filter(models.User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email is already registered."
        )

    # Hash password and store
    hashed_password = security.get_password_hash(user_in.password)
    new_user = models.User(
        name=user_in.name,
        email=user_in.email,
        password_hash=hashed_password,
        phone_number=user_in.phone_number
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    log_activity(db, new_user.id, "Account registered successfully")

    # Send welcome email notification
    try:
        from app.email import send_email_notification
        send_email_notification(
            to_email=new_user.email,
            subject="Welcome to Vaultify",
            template_name="welcome",
            context={"name": new_user.name, "email": new_user.email}
        )
    except Exception as e:
        print(f"Failed to send welcome email: {e}")

    return new_user

@router.post("/login", response_model=schemas.Token)
def login(login_in: schemas.UserLogin, request: Request, response: Response, db: Session = Depends(get_db)):
    client_ip = _client_ip(request)
    # Brake brute-force attempts on both the source IP and the target account
    check_rate_limit(f"login:ip:{client_ip}", max_attempts=10, window_seconds=300)
    check_rate_limit(f"login:email:{login_in.email}", max_attempts=10, window_seconds=300)

    # Verify user
    user = db.query(models.User).filter(models.User.email == login_in.email).first()
    if not user or not security.verify_password(login_in.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password"
        )

    # Check 2FA
    if user.is_2fa_enabled:
        if not login_in.code2fa:
            # Tell frontend 2FA code is needed
            return schemas.Token(
                access_token="",
                token_type="Bearer",
                user_id=user.id,
                name=user.name,
                email=user.email,
                is_2fa_required=True
            )

        # Verify code
        totp = pyotp.TOTP(user.totp_secret)
        if not totp.verify(login_in.code2fa):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid 2FA verification code"
            )

    # Capture client device parameters
    user_agent = request.headers.get("User-Agent", "Unknown")

    # Trigger alert if logging in from a different IP or device agent
    if user.last_login_ip and user.last_login_ua:
        if user.last_login_ip != client_ip or user.last_login_ua != user_agent:
            try:
                from app.email import send_email_notification
                send_email_notification(
                    to_email=user.email,
                    subject="Security Alert: New device/location login detected",
                    template_name="security_alert_login",
                    context={
                        "email": user.email,
                        "ip": client_ip,
                        "user_agent": user_agent
                    }
                )
            except Exception as e:
                print(f"Failed to send security login email: {e}")

    user.last_login_ip = client_ip
    user.last_login_ua = user_agent
    user.last_active = utcnow()
    db.commit()

    # Authenticated: issue token and set the httpOnly session cookie
    access_token = _issue_session(response, user)
    log_activity(db, user.id, "Logged in successfully")

    return schemas.Token(
        access_token=access_token,
        token_type="Bearer",
        user_id=user.id,
        name=user.name,
        email=user.email,
        is_2fa_required=False
    )

@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(settings.COOKIE_NAME, path="/")
    return {"status": "success", "message": "Logged out"}

@router.post("/2fa/setup", response_model=schemas.Setup2FAResponse)
def setup_2fa(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Generate random secret if not already present
    if not current_user.totp_secret:
        current_user.totp_secret = pyotp.random_base32()
        db.commit()
        db.refresh(current_user)

    totp = pyotp.TOTP(current_user.totp_secret)
    qr_uri = totp.provisioning_uri(name=current_user.email, issuer_name="SecureCredentialVault")

    log_activity(db, current_user.id, "Initiated 2FA setup")
    return schemas.Setup2FAResponse(
        secret=current_user.totp_secret,
        qr_code_uri=qr_uri
    )

@router.post("/2fa/verify")
def verify_2fa(verify_in: schemas.Verify2FARequest, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    check_rate_limit(f"2fa:{current_user.id}", max_attempts=10, window_seconds=300)

    if not current_user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="2FA setup not initiated. Call /2fa/setup first."
        )

    totp = pyotp.TOTP(current_user.totp_secret)
    if totp.verify(verify_in.code):
        current_user.is_2fa_enabled = True
        db.commit()
        log_activity(db, current_user.id, "Enabled 2FA security")
        return {"status": "success", "message": "2FA successfully enabled"}
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code. Please try again."
        )

@router.post("/2fa/disable")
def disable_2fa(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.is_2fa_enabled = False
    current_user.totp_secret = None
    db.commit()
    log_activity(db, current_user.id, "Disabled 2FA security")
    return {"status": "success", "message": "2FA successfully disabled"}

@router.get("/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user

@router.post("/forgot-password")
def forgot_password(req: schemas.PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(f"forgot:ip:{_client_ip(request)}", max_attempts=10, window_seconds=900)
    check_rate_limit(f"forgot:email:{req.email}", max_attempts=3, window_seconds=900)

    # Check if user exists
    user = db.query(models.User).filter(models.User.email == req.email).first()

    # Always return success message to prevent user enumeration
    success_response = {
        "status": "success",
        "message": "If the email is associated with a vault, an OTP has been sent."
    }

    if not user:
        return success_response

    # Generate 6-digit numeric OTP
    otp = "".join(random.choices(string.digits, k=6))
    hashed_otp = hashlib.sha256(otp.encode("utf-8")).hexdigest()
    expires_at = utcnow() + datetime.timedelta(minutes=15)

    reset_entry = models.PasswordReset(
        email=req.email,
        otp=hashed_otp,
        expires_at=expires_at
    )
    db.add(reset_entry)
    db.commit()

    # Email the OTP
    try:
        from app.email import send_email_notification
        send_email_notification(
            to_email=user.email,
            subject="Your Master Password Reset OTP",
            template_name="forgot_password",
            context={"otp": otp}
        )
    except Exception as e:
        print(f"Failed to send reset OTP email: {e}")

    return success_response

@router.post("/reset-password")
def reset_password(req: schemas.PasswordResetConfirm, request: Request, db: Session = Depends(get_db)):
    # A 6-digit OTP is brute-forceable without a hard attempt limit
    check_rate_limit(f"reset:ip:{_client_ip(request)}", max_attempts=5, window_seconds=900)
    check_rate_limit(f"reset:email:{req.email}", max_attempts=5, window_seconds=900)

    # Query valid unused OTP within expiration
    submitted_otp_hash = hashlib.sha256(req.otp.encode("utf-8")).hexdigest()
    reset_entry = db.query(models.PasswordReset).filter(
        models.PasswordReset.email == req.email,
        models.PasswordReset.otp == submitted_otp_hash,
        models.PasswordReset.is_used == False,
        models.PasswordReset.expires_at > utcnow()
    ).first()

    if not reset_entry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP code."
        )

    user = db.query(models.User).filter(models.User.email == req.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found."
        )

    # Email access alone must not defeat 2FA: require the TOTP code as well
    if user.is_2fa_enabled:
        if not req.code2fa:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This account has 2FA enabled. Provide your authenticator code (code2fa) to reset the password."
            )
        totp = pyotp.TOTP(user.totp_secret)
        if not totp.verify(req.code2fa):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid 2FA verification code."
            )

    # Update password; invalidate this OTP and any other outstanding ones
    user.password_hash = security.get_password_hash(req.new_password)
    user.token_version = (user.token_version or 0) + 1  # revoke all existing sessions
    reset_entry.is_used = True
    db.query(models.PasswordReset).filter(
        models.PasswordReset.email == req.email,
        models.PasswordReset.is_used == False
    ).update({models.PasswordReset.is_used: True})
    db.commit()

    log_activity(db, user.id, "Master password reset using email OTP")

    # Send email security alert
    client_ip = _client_ip(request)
    user_agent = request.headers.get("User-Agent", "Unknown")
    try:
        from app.email import send_email_notification
        send_email_notification(
            to_email=user.email,
            subject="Security Alert: Master password reset successful",
            template_name="password_changed",
            context={"ip": client_ip, "user_agent": user_agent}
        )
    except Exception as e:
        print(f"Failed to send password changed confirmation email: {e}")

    return {"status": "success", "message": "Master password successfully reset. You can now login with your new credentials."}

# --- Google OAuth2 ---
#
# The JWT is never exposed in a redirect URL. Instead the callback issues a
# short-lived one-time login code; the frontend exchanges it via POST
# /auth/google/exchange, which sets the httpOnly session cookie.
# NOTE: these stores are in-memory and therefore single-process. Move them to
# Redis/DB if the API is run with multiple workers.
_OAUTH_STATE_TTL_SECONDS = 600
_LOGIN_CODE_TTL_SECONDS = 120
_oauth_lock = threading.Lock()
_oauth_states: dict = {}  # state -> expiry (monotonic)
_login_codes: dict = {}   # code -> (user_id, expiry)

def _prune_expired(store: dict) -> None:
    now = time.monotonic()
    for key in [k for k, v in store.items() if (v[1] if isinstance(v, tuple) else v) < now]:
        del store[key]

# Route to trigger Google Login Page redirect
@router.get("/google/login")
def google_login():
    import urllib.parse
    from fastapi.responses import RedirectResponse

    # CSRF protection for the OAuth flow
    state = secrets.token_urlsafe(32)
    with _oauth_lock:
        _prune_expired(_oauth_states)
        _oauth_states[state] = time.monotonic() + _OAUTH_STATE_TTL_SECONDS

    # Construct Google OAuth2 URL redirecting to Google Consent Screen
    params = urllib.parse.urlencode({
        "response_type": "code",
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": f"{settings.BACKEND_URL}/api/auth/google/callback",
        "scope": "openid email profile",
        "state": state,
    })
    return RedirectResponse(url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}")

# Callback route where Google sends the Authorization Code
@router.get("/google/callback")
async def google_callback(code: str, state: str, db: Session = Depends(get_db)):
    from fastapi.responses import RedirectResponse
    import httpx

    with _oauth_lock:
        _prune_expired(_oauth_states)
        if state not in _oauth_states:
            raise HTTPException(status_code=400, detail="Invalid or expired OAuth state. Please retry the sign-in.")
        del _oauth_states[state]

    # 1. Exchange the Authorization Code for access token
    async with httpx.AsyncClient() as client:
        token_res = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": f"{settings.BACKEND_URL}/api/auth/google/callback",
            }
        )
        token_data = token_res.json()

    access_token = token_data.get("access_token")
    if not access_token:
        error_desc = token_data.get("error_description", "Unknown Google Auth Error")
        raise HTTPException(status_code=400, detail=f"Google authentication failed: {error_desc}")

    # 2. Fetch User Profile Info from Google API
    async with httpx.AsyncClient() as client:
        user_info_res = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        user_info = user_info_res.json()

    email = user_info.get("email")
    name = user_info.get("name")

    if not email:
        raise HTTPException(status_code=400, detail="Email not provided by Google")

    # 3. Check if user exists or register them
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        # Create user container with an unguessable password hash since they sign in with Google
        random_pass = secrets.token_hex(16)
        hashed_password = security.get_password_hash(random_pass)
        user = models.User(
            name=name or email.split("@")[0],
            email=email,
            password_hash=hashed_password,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        # Log registration activity
        log_activity(db, user.id, "Account registered successfully via Google Sign-In")

        # Send welcome email notification
        try:
            from app.email import send_email_notification
            send_email_notification(
                to_email=user.email,
                subject="Welcome to Vaultify",
                template_name="welcome",
                context={"name": user.name, "email": user.email}
            )
        except Exception as e:
            print(f"Failed to send welcome email via Google Sign-In: {e}")
    else:
        log_activity(db, user.id, "Logged in via Google Sign-In")

    # 4. Issue a one-time login code; the frontend exchanges it for a session
    login_code = secrets.token_urlsafe(32)
    with _oauth_lock:
        _prune_expired(_login_codes)
        _login_codes[login_code] = (user.id, time.monotonic() + _LOGIN_CODE_TTL_SECONDS)

    return RedirectResponse(url=f"{settings.FRONTEND_URL}/?login_code={login_code}")

@router.post("/google/exchange", response_model=schemas.Token)
def google_exchange(req: schemas.GoogleExchangeRequest, response: Response, db: Session = Depends(get_db)):
    with _oauth_lock:
        _prune_expired(_login_codes)
        entry = _login_codes.pop(req.code, None)

    if not entry:
        raise HTTPException(status_code=400, detail="Invalid or expired login code. Please sign in again.")

    user = db.query(models.User).filter(models.User.id == entry[0]).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    access_token = _issue_session(response, user)
    return schemas.Token(
        access_token=access_token,
        token_type="Bearer",
        user_id=user.id,
        name=user.name,
        email=user.email,
        is_2fa_required=False
    )
