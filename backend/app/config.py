import os
from pydantic_settings import BaseSettings

# Development-only fallbacks. The application REFUSES to start in production
# with any of these values — set real secrets via environment / .env.
#   SECRET_KEY:     e.g.  python -c "import secrets; print(secrets.token_urlsafe(64))"
#   ENCRYPTION_KEY: e.g.  python -c "import os, base64; print(base64.b64encode(os.urandom(32)).decode())"
DEV_SECRET_KEY = "dev_only_jwt_signing_key_do_not_use_in_production"
DEV_ENCRYPTION_KEY = "c3VwZXJfc2VjcmV0X21hc3Rlcl9rZXlfMzJieXRlcyE="

# Previously published placeholder values that must never reach production.
KNOWN_BAD_SECRETS = {
    DEV_SECRET_KEY,
    DEV_ENCRYPTION_KEY,
    "super_secret_jwt_signing_key_change_me_in_production",
    "super_secret_jwt_signing_key_change_me_in_production_123456789",
}

class Settings(BaseSettings):
    PROJECT_NAME: str = "Vaultify"
    API_V1_STR: str = "/api"

    # JWT Auth Configuration
    SECRET_KEY: str = DEV_SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Session cookie (httpOnly) used by the browser client.
    # If the frontend is served from a different domain than the API in
    # production, set COOKIE_SAMESITE=none (requires HTTPS).
    COOKIE_NAME: str = "vault_session"
    COOKIE_SAMESITE: str = "lax"

    # Database
    DATABASE_URL: str = "sqlite:///./vault.db"

    # Master Encryption Key (32 bytes base64 encoded for AES-256)
    ENCRYPTION_KEY: str = DEV_ENCRYPTION_KEY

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

    # Brevo HTTPS email API (preferred when set — works on hosts that block
    # outbound SMTP ports, e.g. Render's free tier). Sender must be a
    # Brevo-verified address; defaults to SMTP_USER if EMAIL_FROM is empty.
    BREVO_API_KEY: str = ""
    EMAIL_FROM: str = ""
    EMAIL_FROM_NAME: str = "Vaultify"

    # Google OAuth2 Credentials
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"
        case_sensitive = True

settings = Settings()

if settings.ENV == "production":
    _misconfigured = []
    if settings.SECRET_KEY in KNOWN_BAD_SECRETS:
        _misconfigured.append("SECRET_KEY")
    if settings.ENCRYPTION_KEY in KNOWN_BAD_SECRETS:
        _misconfigured.append("ENCRYPTION_KEY")
    if _misconfigured:
        raise RuntimeError(
            "CRITICAL: refusing to start in production with default/published "
            f"secrets for: {', '.join(_misconfigured)}. Generate unique values "
            "(see comments in app/config.py) and set them in the environment."
        )
