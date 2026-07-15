import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict

from app import models, schemas
from app.database import get_db
from app.routers.auth import get_current_user
from app.routers.vault import collect_credentials
from app.utils import utcnow

router = APIRouter(prefix="/dashboard", tags=["Security Dashboard"])

def check_is_weak(password: str) -> bool:
    """
    Checks if a password is weak.
    Weak if:
    - Length < 10
    - Missing uppercase, lowercase, digit, or special character
    """
    if len(password) < 10:
        return True
    if not any(c.isupper() for c in password):
        return True
    if not any(c.islower() for c in password):
        return True
    if not any(c.isdigit() for c in password):
        return True
    if not any(c in "!@#$%^&*()_+-=[]{}|;:',.<>?/`~" for c in password):
        return True
    return False

@router.get("/security", response_model=schemas.SecurityDashboardResponse)
def get_security_analysis(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Decrypt server-side for analysis only; the response is masked below so
    # the dashboard never ships plaintext passwords to the client.
    credentials = collect_credentials(current_user, db, include_passwords=True)

    total_credentials = len(credentials)

    # 1. Identify weak passwords
    weak_credentials = []
    for cred in credentials:
        if check_is_weak(cred.password):
            weak_credentials.append(cred)

    # 2. Identify reused passwords
    # Count frequency of each decrypted password
    pwd_counts: Dict[str, List[schemas.CredentialResponse]] = {}
    for cred in credentials:
        pwd_counts.setdefault(cred.password, []).append(cred)

    reused_credentials = []
    for pwd, cred_list in pwd_counts.items():
        if len(cred_list) > 1:
            reused_credentials.extend(cred_list)

    # 3. Identify old credentials (> 90 days old)
    old_credentials = []
    ninety_days_ago = utcnow() - datetime.timedelta(days=90)
    for cred in credentials:
        if cred.updated_at < ninety_days_ago:
            old_credentials.append(cred)

    # Strip plaintext before serializing (the weak/reused/old lists reference
    # the same objects, so masking here masks them everywhere)
    for cred in credentials:
        cred.password = None

    return schemas.SecurityDashboardResponse(
        total_credentials=total_credentials,
        weak_passwords_count=len(weak_credentials),
        reused_passwords_count=len(reused_credentials),
        old_passwords_count=len(old_credentials),
        weak_credentials=weak_credentials,
        reused_credentials=reused_credentials,
        old_credentials=old_credentials
    )
