from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional, Tuple

from app import models, schemas, security
from app.database import get_db
from app.routers.auth import get_current_user, log_activity
from app.utils import utcnow

router = APIRouter(prefix="/vault", tags=["Credential Vault"])

def _decrypt(cred: models.Credential) -> str:
    try:
        return security.decrypt_password(cred.encrypted_password, cred.password_nonce)
    except Exception:
        return "[Decryption Error]"

def _to_response(
    cred: models.Credential,
    owner_name: str,
    permission: str,
    password: Optional[str] = None,
) -> schemas.CredentialResponse:
    return schemas.CredentialResponse(
        id=cred.id,
        owner_id=cred.owner_id,
        owner_name=owner_name,
        website_name=cred.website_name,
        url=cred.url,
        username=cred.username,
        email=cred.email,
        password=password,
        notes=cred.notes,
        tags=cred.tags,
        created_at=cred.created_at,
        updated_at=cred.updated_at,
        permission=permission,
    )

def _emergency_wait_elapsed(trust: models.EmergencyContact) -> bool:
    if trust.access_requested_at is None:
        return False
    elapsed_seconds = (utcnow() - trust.access_requested_at).total_seconds()
    return elapsed_seconds >= trust.wait_days * 24 * 3600

def collect_credentials(
    current_user: models.User,
    db: Session,
    include_passwords: bool = False,
) -> List[schemas.CredentialResponse]:
    """
    All credentials the user can access: owned, shared with them, and unlocked
    emergency vaults. Plaintext passwords are only attached when explicitly
    requested (server-internal analysis); API listings stay masked.
    """
    results: List[schemas.CredentialResponse] = []

    def password_for(cred: models.Credential) -> Optional[str]:
        return _decrypt(cred) if include_passwords else None

    # 1. Owned credentials
    owned_creds = db.query(models.Credential).filter(models.Credential.owner_id == current_user.id).all()
    for cred in owned_creds:
        results.append(_to_response(cred, current_user.name, "owner", password_for(cred)))

    # 2. Credentials shared with the user
    shared_entries = db.query(models.Share).filter(models.Share.shared_to_user_id == current_user.id).all()
    for share in shared_entries:
        cred = share.credential
        if not cred:
            continue
        results.append(_to_response(cred, cred.owner.name, share.permission, password_for(cred)))

    # 3. Emergency-access credentials (approved claims past their wait period)
    emergency_trusts = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.contact_email == current_user.email,
        models.EmergencyContact.status == "approved",
        models.EmergencyContact.access_requested_at != None
    ).all()

    for trust in emergency_trusts:
        if not _emergency_wait_elapsed(trust):
            continue
        owner_creds = db.query(models.Credential).filter(models.Credential.owner_id == trust.owner_id).all()
        for cred in owner_creds:
            owner_name = cred.owner.name if cred.owner else "Unknown"
            results.append(_to_response(cred, owner_name, "emergency", password_for(cred)))

    return results

def _resolve_credential_access(
    cred_id: int,
    current_user: models.User,
    db: Session,
) -> Tuple[models.Credential, str]:
    """Return (credential, permission) or raise 404/403."""
    cred = db.query(models.Credential).filter(models.Credential.id == cred_id).first()
    if not cred:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found"
        )

    if cred.owner_id == current_user.id:
        return cred, "owner"

    share = db.query(models.Share).filter(
        models.Share.credential_id == cred_id,
        models.Share.shared_to_user_id == current_user.id
    ).first()
    if share:
        return cred, share.permission

    trust = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.owner_id == cred.owner_id,
        models.EmergencyContact.contact_email == current_user.email,
        models.EmergencyContact.status == "approved",
        models.EmergencyContact.access_requested_at != None
    ).first()
    if trust and _emergency_wait_elapsed(trust):
        return cred, "emergency"

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have access to this credential"
    )

@router.get("/credentials", response_model=List[schemas.CredentialResponse])
def list_credentials(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Passwords are never included in bulk listings; each one is fetched on
    # demand via GET /credentials/{id}/password so a single response can't
    # leak the whole vault in plaintext.
    return collect_credentials(current_user, db, include_passwords=False)

@router.get("/credentials/{cred_id}/password", response_model=schemas.RevealPasswordResponse)
def reveal_credential_password(cred_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    cred, _permission = _resolve_credential_access(cred_id, current_user, db)
    log_activity(db, current_user.id, f"Revealed password for {cred.website_name}")
    return schemas.RevealPasswordResponse(password=_decrypt(cred))

@router.post("/credentials", response_model=schemas.CredentialResponse, status_code=status.HTTP_201_CREATED)
def create_credential(cred_in: schemas.CredentialCreate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Encrypt password
    enc_password, nonce = security.encrypt_password(cred_in.password)

    new_cred = models.Credential(
        owner_id=current_user.id,
        website_name=cred_in.website_name,
        url=cred_in.url,
        username=cred_in.username,
        email=cred_in.email,
        encrypted_password=enc_password,
        password_nonce=nonce,
        notes=cred_in.notes,
        tags=cred_in.tags
    )

    db.add(new_cred)
    db.commit()
    db.refresh(new_cred)

    log_activity(db, current_user.id, f"Created credential for {cred_in.website_name}")

    return _to_response(new_cred, current_user.name, "owner")

@router.put("/credentials/{cred_id}", response_model=schemas.CredentialResponse)
def update_credential(cred_id: int, cred_in: schemas.CredentialUpdate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    cred, permission = _resolve_credential_access(cred_id, current_user, db)
    if permission not in ("owner", "edit"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to edit this credential"
        )

    # Apply updates
    if cred_in.website_name is not None:
        cred.website_name = cred_in.website_name
    if cred_in.url is not None:
        cred.url = cred_in.url
    if cred_in.username is not None:
        cred.username = cred_in.username
    if cred_in.email is not None:
        cred.email = cred_in.email
    if cred_in.notes is not None:
        cred.notes = cred_in.notes
    if cred_in.tags is not None:
        cred.tags = cred_in.tags

    if cred_in.password is not None:
        enc_password, nonce = security.encrypt_password(cred_in.password)
        cred.encrypted_password = enc_password
        cred.password_nonce = nonce

    cred.updated_at = utcnow()
    db.commit()
    db.refresh(cred)

    log_activity(db, current_user.id, f"Updated credential for {cred.website_name}")

    return _to_response(cred, cred.owner.name, permission)

@router.delete("/credentials/{cred_id}", status_code=status.HTTP_200_OK)
def delete_credential(cred_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    cred = db.query(models.Credential).filter(models.Credential.id == cred_id).first()
    if not cred:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found"
        )

    # Only the owner can delete
    if cred.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the credential owner can delete it"
        )

    website_name = cred.website_name
    db.delete(cred)
    db.commit()

    log_activity(db, current_user.id, f"Deleted credential for {website_name}")
    return {"status": "success", "message": f"Credential for {website_name} deleted successfully"}
