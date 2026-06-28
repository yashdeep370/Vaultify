import os
import base64
from datetime import datetime, timedelta
from typing import Union, Any, Tuple
from jose import jwt, JWTError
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

def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Union[str, None]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None
