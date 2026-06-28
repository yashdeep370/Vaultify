from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import datetime

from app import models, schemas, security
from app.database import get_db
from app.routers.auth import get_current_user, log_activity

router = APIRouter(prefix="/vault", tags=["Credential Vault"])

@router.get("/credentials", response_model=List[schemas.CredentialResponse])
def list_credentials(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    results = []
    
    # 1. Fetch owned credentials
    owned_creds = db.query(models.Credential).filter(models.Credential.owner_id == current_user.id).all()
    for cred in owned_creds:
        try:
            decrypted_pwd = security.decrypt_password(cred.encrypted_password, cred.password_nonce)
        except Exception:
            decrypted_pwd = "[Decryption Error]"
            
        results.append(schemas.CredentialResponse(
            id=cred.id,
            owner_id=cred.owner_id,
            owner_name=current_user.name,
            website_name=cred.website_name,
            url=cred.url,
            username=cred.username,
            email=cred.email,
            password=decrypted_pwd,
            notes=cred.notes,
            tags=cred.tags,
            created_at=cred.created_at,
            updated_at=cred.updated_at,
            permission="owner"
        ))
        
    # 2. Fetch shared credentials
    shared_entries = db.query(models.Share).filter(models.Share.shared_to_user_id == current_user.id).all()
    for share in shared_entries:
        cred = share.credential
        if not cred:
            continue
        try:
            decrypted_pwd = security.decrypt_password(cred.encrypted_password, cred.password_nonce)
        except Exception:
            decrypted_pwd = "[Decryption Error]"
            
        results.append(schemas.CredentialResponse(
            id=cred.id,
            owner_id=cred.owner_id,
            owner_name=cred.owner.name,
            website_name=cred.website_name,
            url=cred.url,
            username=cred.username,
            email=cred.email,
            password=decrypted_pwd,
            notes=cred.notes,
            tags=cred.tags,
            created_at=cred.created_at,
            updated_at=cred.updated_at,
            permission=share.permission
        ))
        
    # 3. Fetch emergency credentials
    emergency_trusts = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.contact_email == current_user.email,
        models.EmergencyContact.status == "approved",
        models.EmergencyContact.access_requested_at != None
    ).all()
    
    for trust in emergency_trusts:
        # Check if wait days have elapsed
        elapsed_seconds = (datetime.datetime.utcnow() - trust.access_requested_at).total_seconds()
        wait_seconds = trust.wait_days * 24 * 3600
        
        if elapsed_seconds >= wait_seconds:
            owner_creds = db.query(models.Credential).filter(models.Credential.owner_id == trust.owner_id).all()
            for cred in owner_creds:
                try:
                    decrypted_pwd = security.decrypt_password(cred.encrypted_password, cred.password_nonce)
                except Exception:
                    decrypted_pwd = "[Decryption Error]"
                    
                results.append(schemas.CredentialResponse(
                    id=cred.id,
                    owner_id=cred.owner_id,
                    owner_name=cred.owner.name if cred.owner else "Unknown",
                    website_name=cred.website_name,
                    url=cred.url,
                    username=cred.username,
                    email=cred.email,
                    password=decrypted_pwd,
                    notes=cred.notes,
                    tags=cred.tags,
                    created_at=cred.created_at,
                    updated_at=cred.updated_at,
                    permission="emergency"
                ))
        
    return results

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
    
    return schemas.CredentialResponse(
        id=new_cred.id,
        owner_id=new_cred.owner_id,
        owner_name=current_user.name,
        website_name=new_cred.website_name,
        url=new_cred.url,
        username=new_cred.username,
        email=new_cred.email,
        password=cred_in.password,
        notes=new_cred.notes,
        tags=new_cred.tags,
        created_at=new_cred.created_at,
        updated_at=new_cred.updated_at,
        permission="owner"
    )

@router.put("/credentials/{cred_id}", response_model=schemas.CredentialResponse)
def update_credential(cred_id: int, cred_in: schemas.CredentialUpdate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    cred = db.query(models.Credential).filter(models.Credential.id == cred_id).first()
    if not cred:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found"
        )
        
    # Check permissions
    is_owner = cred.owner_id == current_user.id
    share = None
    if not is_owner:
        share = db.query(models.Share).filter(
            models.Share.credential_id == cred_id,
            models.Share.shared_to_user_id == current_user.id
        ).first()
        if not share or share.permission != "edit":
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
        
    cred.updated_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(cred)
    
    log_activity(db, current_user.id, f"Updated credential for {cred.website_name}")
    
    # Decrypt password for response
    try:
        decrypted_pwd = security.decrypt_password(cred.encrypted_password, cred.password_nonce)
    except Exception:
        decrypted_pwd = "[Decryption Error]"
        
    return schemas.CredentialResponse(
        id=cred.id,
        owner_id=cred.owner_id,
        owner_name=cred.owner.name,
        website_name=cred.website_name,
        url=cred.url,
        username=cred.username,
        email=cred.email,
        password=decrypted_pwd,
        notes=cred.notes,
        tags=cred.tags,
        created_at=cred.created_at,
        updated_at=cred.updated_at,
        permission="owner" if is_owner else share.permission
    )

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
