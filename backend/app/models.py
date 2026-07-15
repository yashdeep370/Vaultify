# pyrefly: ignore [missing-import]
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, Boolean, UniqueConstraint
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import relationship
from app.database import Base
from app.utils import utcnow

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    phone_number = Column(String, nullable=True)
    totp_secret = Column(String, nullable=True)  # For 2FA
    is_2fa_enabled = Column(Boolean, default=False)
    # Bumped on password reset to revoke all previously issued JWTs
    token_version = Column(Integer, default=0, nullable=False)
    last_active = Column(DateTime, default=utcnow)
    last_login_ip = Column(String, nullable=True)
    last_login_ua = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    # Relationships
    credentials = relationship("Credential", back_populates="owner", cascade="all, delete-orphan")
    logs = relationship("ActivityLog", back_populates="user", cascade="all, delete-orphan")

class Credential(Base):
    __tablename__ = "credentials"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    website_name = Column(String, nullable=False, index=True)
    url = Column(String, nullable=True)
    username = Column(String, nullable=False)
    email = Column(String, nullable=True)
    encrypted_password = Column(Text, nullable=False)
    password_nonce = Column(String, nullable=False)  # IV/Nonce for AES-GCM
    notes = Column(Text, nullable=True)
    tags = Column(String, nullable=True)  # Comma-separated tags, e.g., "work,aws"
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    owner = relationship("User", back_populates="credentials")
    shares = relationship("Share", back_populates="credential", cascade="all, delete-orphan")

class Share(Base):
    __tablename__ = "shares"
    __table_args__ = (
        UniqueConstraint("credential_id", "shared_to_user_id", name="uq_share_credential_recipient"),
    )

    id = Column(Integer, primary_key=True, index=True)
    credential_id = Column(Integer, ForeignKey("credentials.id", ondelete="CASCADE"), nullable=False)
    shared_to_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    permission = Column(String, default="view")  # "view" or "edit"
    shared_at = Column(DateTime, default=utcnow)

    # Relationships
    credential = relationship("Credential", back_populates="shares")
    shared_to_user = relationship("User", foreign_keys=[shared_to_user_id])

class ActivityLog(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action = Column(String, nullable=False)
    timestamp = Column(DateTime, default=utcnow)

    # Relationships
    user = relationship("User", back_populates="logs")

class PasswordReset(Base):
    __tablename__ = "password_resets"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, index=True, nullable=False)
    otp = Column(String, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    contact_email = Column(String, index=True, nullable=False)
    contact_phone = Column(String, nullable=True)
    wait_days = Column(Integer, default=30)
    status = Column(String, default="pending")  # "pending", "approved"
    access_requested_at = Column(DateTime, nullable=True)  # Set when contact requests access
    created_at = Column(DateTime, default=utcnow)

    # Relationships
    owner = relationship("User", foreign_keys=[owner_id])
