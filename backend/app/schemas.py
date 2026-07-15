from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

# --- Auth Schemas ---

class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8)
    phone_number: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    code2fa: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: int
    name: str
    email: str
    is_2fa_required: bool = False

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    phone_number: Optional[str]
    is_2fa_enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Setup2FAResponse(BaseModel):
    secret: str
    qr_code_uri: str

class Verify2FARequest(BaseModel):
    code: str

class GoogleExchangeRequest(BaseModel):
    code: str

# --- Credential Schemas ---

class CredentialCreate(BaseModel):
    website_name: str = Field(..., min_length=1)
    url: Optional[str] = None
    username: str = Field(..., min_length=1)
    email: Optional[str] = None
    password: str = Field(..., min_length=1)
    notes: Optional[str] = None
    tags: Optional[str] = None

class CredentialUpdate(BaseModel):
    website_name: Optional[str] = None
    url: Optional[str] = None
    username: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None  # Optional update
    notes: Optional[str] = None
    tags: Optional[str] = None

class CredentialResponse(BaseModel):
    id: int
    owner_id: int
    owner_name: str
    website_name: str
    url: Optional[str] = None
    username: str
    email: Optional[str] = None
    # Never populated in bulk listings; fetch on demand via
    # GET /vault/credentials/{id}/password
    password: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    permission: str  # "owner", "view", or "edit"

    class Config:
        from_attributes = True

# --- Sharing Schemas ---

class ShareCreate(BaseModel):
    credential_id: int
    shared_to_email: EmailStr
    permission: str = Field("view", pattern="^(view|edit)$")

class ShareResponse(BaseModel):
    id: int
    credential_id: int
    website_name: str
    username: str
    shared_to_user_id: int
    shared_to_email: str
    shared_to_name: str
    permission: str
    shared_at: datetime

    class Config:
        from_attributes = True

# --- Dashboard & Activity Log Schemas ---

class SecurityDashboardResponse(BaseModel):
    total_credentials: int
    weak_passwords_count: int
    reused_passwords_count: int
    old_passwords_count: int  # older than 90 days
    weak_credentials: List[CredentialResponse]
    reused_credentials: List[CredentialResponse]
    old_credentials: List[CredentialResponse]

class ActivityLogResponse(BaseModel):
    id: int
    user_id: int
    action: str
    timestamp: datetime

    class Config:
        from_attributes = True

# --- Recovery & Emergency Contacts Schemas ---

class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordResetConfirm(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=8)
    code2fa: Optional[str] = None  # Required when the account has 2FA enabled

class RevealPasswordResponse(BaseModel):
    password: str

class EmergencyContactCreate(BaseModel):
    contact_email: EmailStr
    contact_phone: Optional[str] = None
    wait_days: int = Field(30, ge=0)

class EmergencyContactResponse(BaseModel):
    id: int
    owner_id: int
    owner_name: str
    owner_email: str
    contact_email: str
    contact_phone: Optional[str]
    wait_days: int
    status: str
    access_requested_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True
