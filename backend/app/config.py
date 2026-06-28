import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Vaultify"
    API_V1_STR: str = "/api"
    
    # JWT Auth Configuration
    SECRET_KEY: str = "super_secret_jwt_signing_key_change_me_in_production_123456789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    # Database
    DATABASE_URL: str = "sqlite:///./vault.db"
    
    # Master Encryption Key (32 bytes base64 encoded for AES-256)
    ENCRYPTION_KEY: str = "c3VwZXJfc2VjcmV0X21hc3Rlcl9rZXlfMzJieXRlcyE="

    # Environment and CORS
    ENV: str = "development"
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"

    # SMTP Configuration (supports real Gmail outbox)
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    # Google OAuth2 Credentials
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"
        case_sensitive = True

settings = Settings()
