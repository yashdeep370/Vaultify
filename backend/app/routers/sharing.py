from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import models, schemas
from app.database import get_db
from app.routers.auth import get_current_user, log_activity

router = APIRouter(prefix="/shares", tags=["Credential Sharing"])

@router.post("/share", response_model=schemas.ShareResponse, status_code=status.HTTP_201_CREATED)
def share_credential(share_in: schemas.ShareCreate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. Fetch credential
    cred = db.query(models.Credential).filter(models.Credential.id == share_in.credential_id).first()
    if not cred:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Credential not found"
        )
        
    # 2. Check if current user is the owner
    if cred.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the credential owner can share it"
        )
        
    # 3. Find recipient user
    recipient = db.query(models.User).filter(models.User.email == share_in.shared_to_email).first()
    if not recipient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipient user not found. Please verify the email address."
        )
        
    # 4. Prevent sharing with oneself
    if recipient.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot share a credential with yourself"
        )
        
    # 5. Check if already shared
    existing_share = db.query(models.Share).filter(
        models.Share.credential_id == share_in.credential_id,
        models.Share.shared_to_user_id == recipient.id
    ).first()
    
    if existing_share:
        # Update permission if it's changing
        existing_share.permission = share_in.permission
        db.commit()
        db.refresh(existing_share)
        
        log_activity(db, current_user.id, f"Updated sharing permission for {cred.website_name} with {recipient.email} to {share_in.permission}")
        return schemas.ShareResponse(
            id=existing_share.id,
            credential_id=existing_share.credential_id,
            website_name=cred.website_name,
            username=cred.username,
            shared_to_user_id=recipient.id,
            shared_to_email=recipient.email,
            shared_to_name=recipient.name,
            permission=existing_share.permission,
            shared_at=existing_share.shared_at
        )
        
    # 6. Create new share
    new_share = models.Share(
        credential_id=share_in.credential_id,
        shared_to_user_id=recipient.id,
        permission=share_in.permission
    )
    db.add(new_share)
    db.commit()
    db.refresh(new_share)
    
    log_activity(db, current_user.id, f"Shared credential {cred.website_name} with {recipient.email} ({share_in.permission})")
    
    # Send email notification to recipient
    try:
        from app.email import send_email_notification
        send_email_notification(
            to_email=recipient.email,
            subject=f"Shared Credential Alert: {cred.website_name}",
            template_name="shared_credential",
            context={
                "owner_name": current_user.name,
                "owner_email": current_user.email,
                "website_name": cred.website_name,
                "username": cred.username,
                "permission": share_in.permission
            }
        )
    except Exception as e:
        print(f"Failed to send sharing notification email: {e}")
        
    return schemas.ShareResponse(
        id=new_share.id,
        credential_id=new_share.credential_id,
        website_name=cred.website_name,
        username=cred.username,
        shared_to_user_id=recipient.id,
        shared_to_email=recipient.email,
        shared_to_name=recipient.name,
        permission=new_share.permission,
        shared_at=new_share.shared_at
    )

@router.get("", response_model=List[schemas.ShareResponse])
def list_shares(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Fetch all shares where:
    # A) Credential owner is the current user (shares sent)
    # B) Recipient is the current user (shares received)
    
    shares_sent = db.query(models.Share).join(models.Credential).filter(
        models.Credential.owner_id == current_user.id
    ).all()
    
    shares_received = db.query(models.Share).filter(
        models.Share.shared_to_user_id == current_user.id
    ).all()
    
    results = []
    
    # Add shares sent
    for share in shares_sent:
        cred = share.credential
        recipient = share.shared_to_user
        results.append(schemas.ShareResponse(
            id=share.id,
            credential_id=share.credential_id,
            website_name=cred.website_name if cred else "Unknown Website",
            username=cred.username if cred else "Unknown Username",
            shared_to_user_id=share.shared_to_user_id,
            shared_to_email=recipient.email if recipient else "Unknown",
            shared_to_name=recipient.name if recipient else "Unknown",
            permission=share.permission,
            shared_at=share.shared_at
        ))
        
    # Add shares received
    for share in shares_received:
        cred = share.credential
        recipient = share.shared_to_user
        results.append(schemas.ShareResponse(
            id=share.id,
            credential_id=share.credential_id,
            website_name=cred.website_name if cred else "Unknown Website",
            username=cred.username if cred else "Unknown Username",
            shared_to_user_id=share.shared_to_user_id,
            shared_to_email=recipient.email if recipient else "Unknown",
            shared_to_name=recipient.name if recipient else "Unknown",
            permission=share.permission,
            shared_at=share.shared_at
        ))
        
    return results

@router.put("/{share_id}", response_model=schemas.ShareResponse)
def update_share_permission(share_id: int, permission: str, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    if permission not in ["view", "edit"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Permission must be either 'view' or 'edit'"
        )
        
    share = db.query(models.Share).filter(models.Share.id == share_id).first()
    if not share:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Share entry not found"
        )
        
    cred = share.credential
    if not cred or cred.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the credential owner can update sharing permissions"
        )
        
    share.permission = permission
    db.commit()
    db.refresh(share)
    
    log_activity(db, current_user.id, f"Updated sharing permission for {cred.website_name} to {permission}")
    
    recipient = share.shared_to_user
    return schemas.ShareResponse(
        id=share.id,
        credential_id=share.credential_id,
        website_name=cred.website_name,
        username=cred.username,
        shared_to_user_id=share.shared_to_user_id,
        shared_to_email=recipient.email if recipient else "Unknown",
        shared_to_name=recipient.name if recipient else "Unknown",
        permission=share.permission,
        shared_at=share.shared_at
    )

@router.delete("/{share_id}", status_code=status.HTTP_200_OK)
def revoke_share(share_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    share = db.query(models.Share).filter(models.Share.id == share_id).first()
    if not share:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Share entry not found"
        )
        
    cred = share.credential
    
    # Authorized if current user is owner OR recipient
    is_owner = cred and cred.owner_id == current_user.id
    is_recipient = share.shared_to_user_id == current_user.id
    
    if not is_owner and not is_recipient:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to revoke this share access"
        )
        
    recipient_email = share.shared_to_user.email if share.shared_to_user else "Unknown"
    website_name = cred.website_name if cred else "Unknown"
    
    db.delete(share)
    db.commit()
    
    log_activity(db, current_user.id, f"Revoked share access of {website_name} for {recipient_email}")
    return {"status": "success", "message": f"Share access to {website_name} revoked successfully"}
