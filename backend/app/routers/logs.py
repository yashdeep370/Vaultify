from fastapi import APIRouter, Depends

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session
from typing import List

from app import models, schemas
from app.database import get_db
from app.routers.auth import get_current_user

router = APIRouter(prefix="/logs", tags=["Activity Logs"])

@router.get("", response_model=List[schemas.ActivityLogResponse])
def get_activity_logs(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Retrieve logs, ordering by timestamp in descending order (newest first)
    logs = db.query(models.ActivityLog).filter(
        models.ActivityLog.user_id == current_user.id
    ).order_by(models.ActivityLog.timestamp.desc()).all()
    
    return logs
