import os
import base64
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple, Union, Any

import jwt
from passlib.context import CryptContext
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from app.config import settings

# Password hashing configuration using Argon2
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# Initialize AESGCM encryption key
try:
    key_bytes = base64.b64decode(settings.ENCRYPTION_KEY)
    # Ensure key is 32 bytes (256 bits)
    if len(key_bytes) != 32:
        raise ValueError("Encryption key must decode to exactly 32 bytes for AES-256.")
    aesgcm = AESGCM(key_bytes)
except Exception as e:
    if settings.ENV == "production":
        raise RuntimeError(
            f"CRITICAL ERROR: Failed to load vault master encryption key in production. "
            f"The application cannot start under unsafe state: {str(e)}"
        )
    else:
        # Fallback key generation for development if decoding fails or key length is wrong
        print(f"Warning: Failed to load master key ({str(e)}). Generating a temporary key for this session.")
        temp_key = AESGCM.generate_key(bit_length=256)
        aesgcm = AESGCM(temp_key)

# --- Password Hashing ---

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False

# --- AES-256-GCM Encryption & Decryption ---

def encrypt_password(plaintext_password: str) -> Tuple[str, str]:
    """
    Encrypts plaintext password using AES-256-GCM.
    Returns: (ciphertext_b64, nonce_b64)
    """
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, plaintext_password.encode('utf-8'), None)

    ciphertext_b64 = base64.b64encode(ciphertext).decode('utf-8')
    nonce_b64 = base64.b64encode(nonce).decode('utf-8')
    return ciphertext_b64, nonce_b64

def decrypt_password(ciphertext_b64: str, nonce_b64: str) -> str:
    """
    Decrypts AES-256-GCM ciphertext using the unique nonce.
    Returns: plaintext password
    """
    ciphertext = base64.b64decode(ciphertext_b64.encode('utf-8'))
    nonce = base64.b64decode(nonce_b64.encode('utf-8'))

    plaintext_bytes = aesgcm.decrypt(nonce, ciphertext, None)
    return plaintext_bytes.decode('utf-8')

# --- JWT Tokens ---

def create_access_token(
    subject: Union[str, Any],
    token_version: int = 0,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Issues a signed JWT. `token_version` is compared against the user's current
    version on every request, so bumping the version (e.g. after a password
    reset) revokes all previously issued tokens.
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {"exp": expire, "sub": str(subject), "ver": token_version}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Tuple[Optional[str], int]:
    """
    Returns (subject, token_version) for a valid token, or (None, 0) otherwise.
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload.get("sub"), int(payload.get("ver", 0))
    except (jwt.PyJWTError, TypeError, ValueError):
        return None, 0
