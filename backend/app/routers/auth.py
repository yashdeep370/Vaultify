import datetime
import random
import string
import pyotp
import hashlib
from fastapi import APIRouter, Depends, HTTPException, status, Security, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app import models, schemas, security
from app.database import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])
security_bearer = HTTPBearer()

def get_current_user(
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security_bearer)
) -> models.User:
    token = credentials.credentials
    email = security.decode_access_token(token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    # Update user activity timestamp
    user.last_active = datetime.datetime.utcnow()
    db.commit()
    db.refresh(user)
    return user

# Helper to log actions
def log_activity(db: Session, user_id: int, action: str):
    db_log = models.ActivityLog(user_id=user_id, action=action)
    db.add(db_log)
    db.commit()

@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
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
def login(login_in: schemas.UserLogin, request: Request, db: Session = Depends(get_db)):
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
    client_ip = request.client.host if request.client else "Unknown"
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
    user.last_active = datetime.datetime.utcnow()
    db.commit()
    
    # Authenticated, generate access token
    access_token = security.create_access_token(subject=user.email)
    log_activity(db, user.id, "Logged in successfully")
    
    return schemas.Token(
        access_token=access_token,
        token_type="Bearer",
        user_id=user.id,
        name=user.name,
        email=user.email,
        is_2fa_required=False
    )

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
def forgot_password(req: schemas.PasswordResetRequest, db: Session = Depends(get_db)):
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
    expires_at = datetime.datetime.utcnow() + datetime.timedelta(minutes=15)
    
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
    # Query valid unused OTP within expiration
    submitted_otp_hash = hashlib.sha256(req.otp.encode("utf-8")).hexdigest()
    reset_entry = db.query(models.PasswordReset).filter(
        models.PasswordReset.email == req.email,
        models.PasswordReset.otp == submitted_otp_hash,
        models.PasswordReset.is_used == False,
        models.PasswordReset.expires_at > datetime.datetime.utcnow()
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
        
    # Update password
    user.password_hash = security.get_password_hash(req.new_password)
    reset_entry.is_used = True
    db.commit()
    
    log_activity(db, user.id, "Master password reset using email OTP")
    
    # Send email security alert
    client_ip = request.client.host if request.client else "Unknown"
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

# Route to trigger Google Login Page redirect
@router.get("/google/login")
def google_login():
    from app.config import settings
    from fastapi.responses import RedirectResponse
    
    # Construct Google OAuth2 URL redirecting to Google Consent Screen
    google_auth_url = (
        "https://accounts.google.com/o/oauth2/v2/auth"
        f"?response_type=code"
        f"&client_id={settings.GOOGLE_CLIENT_ID}"
        f"&redirect_uri={settings.BACKEND_URL}/api/auth/google/callback"
        f"&scope=openid%20email%20profile"
    )
    return RedirectResponse(url=google_auth_url)

# Callback route where Google sends the Authorization Code
@router.get("/google/callback")
async def google_callback(code: str, db: Session = Depends(get_db)):
    from app.config import settings
    from fastapi.responses import RedirectResponse
    import httpx
    import urllib.parse
    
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
        import secrets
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

    # 4. Generate JWT access token for Vaultify session
    vault_token = security.create_access_token(subject=user.email)
    
    # Redirect back to frontend dashboard with token url query parameters
    frontend_redirect_url = (
        f"{settings.FRONTEND_URL}/?token={vault_token}"
        f"&name={urllib.parse.quote(user.name)}"
        f"&email={urllib.parse.quote(user.email)}"
        f"&id={user.id}"
    )
    return RedirectResponse(url=frontend_redirect_url)
