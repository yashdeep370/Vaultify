import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app import models, schemas
from app.database import get_db
from app.routers.auth import get_current_user, log_activity

router = APIRouter(prefix="/emergency", tags=["Emergency Access"])

@router.post("/contacts", response_model=schemas.EmergencyContactResponse, status_code=status.HTTP_201_CREATED)
def add_emergency_contact(contact_in: schemas.EmergencyContactCreate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. Prevent adding oneself
    if contact_in.contact_email == current_user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot list yourself as an emergency contact."
        )
        
    # 2. Check if contact user exists
    contact_user = db.query(models.User).filter(models.User.email == contact_in.contact_email).first()
    if not contact_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The specified contact user is not registered in SecureVault. Please verify the email address."
        )
        
    # 3. Check if already added
    existing = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.owner_id == current_user.id,
        models.EmergencyContact.contact_email == contact_in.contact_email
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This user is already listed as one of your emergency contacts."
        )
        
    # 4. Create new contact invite
    new_contact = models.EmergencyContact(
        owner_id=current_user.id,
        contact_email=contact_in.contact_email,
        contact_phone=contact_in.contact_phone,
        wait_days=contact_in.wait_days,
        status="pending"
    )
    db.add(new_contact)
    db.commit()
    db.refresh(new_contact)
    
    log_activity(db, current_user.id, f"Added emergency contact: {contact_in.contact_email} (Wait: {contact_in.wait_days}d)")
    
    return schemas.EmergencyContactResponse(
        id=new_contact.id,
        owner_id=new_contact.owner_id,
        owner_name=current_user.name,
        owner_email=current_user.email,
        contact_email=new_contact.contact_email,
        contact_phone=new_contact.contact_phone,
        wait_days=new_contact.wait_days,
        status=new_contact.status,
        access_requested_at=new_contact.access_requested_at,
        created_at=new_contact.created_at
    )

@router.get("/contacts", response_model=List[schemas.EmergencyContactResponse])
def list_emergency_contacts(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Fetch:
    # A) Contacts listed by the user (Sent trusts)
    # B) Users who listed this user as contact (Incoming trusts)
    
    contacts_sent = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.owner_id == current_user.id
    ).all()
    
    contacts_received = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.contact_email == current_user.email
    ).all()
    
    results = []
    
    # Process sent contacts
    for c in contacts_sent:
        results.append(schemas.EmergencyContactResponse(
            id=c.id,
            owner_id=c.owner_id,
            owner_name=current_user.name,
            owner_email=current_user.email,
            contact_email=c.contact_email,
            contact_phone=c.contact_phone,
            wait_days=c.wait_days,
            status=c.status,
            access_requested_at=c.access_requested_at,
            created_at=c.created_at
        ))
        
    # Process received contacts
    for c in contacts_received:
        results.append(schemas.EmergencyContactResponse(
            id=c.id,
            owner_id=c.owner_id,
            owner_name=c.owner.name if c.owner else "Unknown",
            owner_email=c.owner.email if c.owner else "Unknown",
            contact_email=c.contact_email,
            contact_phone=c.contact_phone,
            wait_days=c.wait_days,
            status=c.status,
            access_requested_at=c.access_requested_at,
            created_at=c.created_at
        ))
        
    return results

@router.put("/contacts/{contact_id}/approve", response_model=schemas.EmergencyContactResponse)
def approve_contact_request(contact_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    contact = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.id == contact_id,
        models.EmergencyContact.contact_email == current_user.email
    ).first()
    
    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending emergency contact invite not found."
        )
        
    contact.status = "approved"
    db.commit()
    db.refresh(contact)
    
    log_activity(db, current_user.id, f"Approved emergency contact request from {contact.owner.email}")
    
    return schemas.EmergencyContactResponse(
        id=contact.id,
        owner_id=contact.owner_id,
        owner_name=contact.owner.name if contact.owner else "Unknown",
        owner_email=contact.owner.email if contact.owner else "Unknown",
        contact_email=contact.contact_email,
        contact_phone=contact.contact_phone,
        wait_days=contact.wait_days,
        status=contact.status,
        access_requested_at=contact.access_requested_at,
        created_at=contact.created_at
    )

@router.post("/contacts/{contact_id}/claim", response_model=schemas.EmergencyContactResponse)
def initiate_access_claim(contact_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Contact user claims access
    contact = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.id == contact_id,
        models.EmergencyContact.contact_email == current_user.email
    ).first()
    
    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency contact trust not found."
        )
        
    if contact.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Emergency access cannot be claimed before the invite is approved."
        )
        
    if contact.access_requested_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Emergency access claim is already active."
        )
        
    contact.access_requested_at = datetime.datetime.utcnow()
    db.commit()
    db.refresh(contact)
    
    log_activity(db, current_user.id, f"Claimed emergency vault access of {contact.owner.email}")
    
    # Send email security alert to vault owner
    try:
        from app.email import send_email_notification
        send_email_notification(
            to_email=contact.owner.email,
            subject="🚨 SECURITY ALERT: Emergency Access Claimed!",
            template_name="emergency_claim",
            context={
                "contact_email": current_user.email,
                "wait_days": contact.wait_days
            }
        )
    except Exception as e:
        print(f"Failed to send emergency claim email alert: {e}")
        
    return schemas.EmergencyContactResponse(
        id=contact.id,
        owner_id=contact.owner_id,
        owner_name=contact.owner.name if contact.owner else "Unknown",
        owner_email=contact.owner.email if contact.owner else "Unknown",
        contact_email=contact.contact_email,
        contact_phone=contact.contact_phone,
        wait_days=contact.wait_days,
        status=contact.status,
        access_requested_at=contact.access_requested_at,
        created_at=contact.created_at
    )

@router.post("/contacts/{contact_id}/veto", response_model=schemas.EmergencyContactResponse)
def veto_access_claim(contact_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Owner rejects/cancels the access claim
    contact = db.query(models.EmergencyContact).filter(
        models.EmergencyContact.id == contact_id,
        models.EmergencyContact.owner_id == current_user.id
    ).first()
    
    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency contact not found."
        )
        
    if contact.access_requested_at is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active emergency claim to veto."
        )
        
    contact.access_requested_at = None
    db.commit()
    db.refresh(contact)
    
    log_activity(db, current_user.id, f"Vetoed emergency vault claim by {contact.contact_email}")
    
    return schemas.EmergencyContactResponse(
        id=contact.id,
        owner_id=contact.owner_id,
        owner_name=current_user.name,
        owner_email=current_user.email,
        contact_email=contact.contact_email,
        contact_phone=contact.contact_phone,
        wait_days=contact.wait_days,
        status=contact.status,
        access_requested_at=contact.access_requested_at,
        created_at=contact.created_at
    )

@router.delete("/contacts/{contact_id}", status_code=status.HTTP_200_OK)
def delete_emergency_contact(contact_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    contact = db.query(models.EmergencyContact).filter(models.EmergencyContact.id == contact_id).first()
    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emergency contact trust relation not found."
        )
        
    # Authorized if current user is owner OR contact
    is_owner = contact.owner_id == current_user.id
    is_contact = contact.contact_email == current_user.email
    
    if not is_owner and not is_contact:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to revoke this emergency trust relationship."
        )
        
    other_party = contact.contact_email if is_owner else contact.owner.email
    db.delete(contact)
    db.commit()
    
    log_activity(db, current_user.id, f"Revoked emergency trust relationship with {other_party}")
    return {"status": "success", "message": "Emergency contact revoked successfully."}
