# Vaultify 

Vaultify is a premium, glassmorphic Credential Manager. Stored passwords are encrypted at rest with AES-256-GCM (server-managed master key), protected by Argon2 master-password hashing, multi-factor authentication (2FA), rate-limited auth endpoints, httpOnly cookie sessions, activity logging, secure resource sharing, security dashboards, emergency recovery, and Google OAuth2 integration.

> **Security model (honest version):** Vaultify performs *server-side* encryption. The API server holds the master `ENCRYPTION_KEY` and decrypts credentials on demand, so anyone controlling the server and its key can read vault contents. This is **not** a zero-knowledge design (where keys are derived client-side from the master password and the server only ever sees ciphertext). Treat the server and its environment secrets accordingly.

---

## 🚀 Key Features

* **Encryption at Rest**: Credential passwords are encrypted with AES-256-GCM (unique nonce per write) before storage; plaintext is never included in bulk API listings — each password is revealed on demand and the access is audit-logged.
* **Hardened Sessions**: JWTs delivered as httpOnly cookies (not readable by JS), revoked automatically on password reset via token versioning.
* **Brute-Force Protection**: Login, 2FA, and OTP endpoints are rate limited per IP and per account.
* **Premium Glassmorphic UI**: Sleek, modern, and dark-themed React SPA styled with Tailwind CSS and premium micro-interactions.
* **Two-Factor Authentication (2FA)**: TOTP codes compatible with Google Authenticator, Duo, etc. — also required for password resets on 2FA-enabled accounts.
* **Security Auditing Dashboard**: Scans all credentials for password strength, aging, and duplication to generate a live Security Score.
* **Granular Shared Vaults**: Securely share login credentials with trusted colleagues under View-Only or Co-Owner permissions.
* **Emergency Custody Access**: Nominate emergency contacts who can request claim access to your vault after a customizable fallback waiting period (vetoable by the owner).
* **Google OAuth2 Integration**: Sign-in via Google with CSRF `state` validation; the session is established through a short-lived one-time code exchange, never a token in the URL.

---

## 📁 Repository Structure

```text
Password Manager/
├── backend/                  # FastAPI Backend API (Python)
│   ├── app/                  # Main application package
│   │   ├── routers/          # Route controllers (Auth, Vault, Sharing, Dashboard, etc.)
│   │   ├── config.py         # App configuration settings (.env loading)
│   │   ├── database.py       # SQLAlchemy connection logic (PostgreSQL/SQLite)
│   │   └── models.py         # DB Schemas
│   ├── requirements.txt      # Backend Python dependencies
│   └── .env                  # Configuration variables (git-ignored)
└── frontend/                 # React Frontend Client (Vite + TypeScript)
    ├── src/                  # React components & hooks
    │   ├── components/       # Pages & UI Components (Auth, Dashboard, Vault)
    │   ├── utils/            # Helper functions and fetch client (api.ts)
    │   └── App.tsx           # Application Core
    ├── tailwind.config.js    # Styling Config
    └── package.json          # Node scripts & dependencies
```

---

## 🛠️ Local Development Setup

Ensure you have the following prerequisites installed:
* **Python 3.11+**
* **Node.js v20+** and **npm**

### 1. Backend Setup (FastAPI)

1. Open your terminal inside the `/backend` directory:
   ```bash
   cd backend
   ```
2. Set up and activate a virtual environment:
   ```bash
   # Windows PowerShell
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. Install required Python packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure your `.env` file (see [Environment Variables](#-environment-variables) below).
5. Start the Uvicorn server:
   ```bash
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
   * **API Docs**: View interactive swagger documentation at `http://127.0.0.1:8000/docs`.

---

### 2. Frontend Setup (React + Vite)

1. Open a new terminal inside the `/frontend` directory:
   ```bash
   cd frontend
   ```
2. Install Node dependencies:
   ```bash
   npm install
   ```
3. Start the local Vite developer server:
   ```bash
   npm run dev -- --host 127.0.0.1
   ```
   * **Frontend Application**: Live at `http://127.0.0.1:5173/`.

---

## 🔑 Environment Variables (`backend/.env`)

Create a `.env` file in the `backend/` directory to configure credentials.

**Never reuse example/published values for secrets.** Generate your own:

```bash
# JWT signing key
python -c "import secrets; print(secrets.token_urlsafe(64))"
# AES-256 master key (32 random bytes, base64)
python -c "import os, base64; print(base64.b64encode(os.urandom(32)).decode())"
```

```ini
# JWT configuration — paste your own generated value
SECRET_KEY=<paste generated token_urlsafe value>

# Master encryption key (base64, must decode to exactly 32 bytes)
ENCRYPTION_KEY=<paste generated base64 value>

# Environment and hosts
# NOTE: with ENV=production the app REFUSES to start if SECRET_KEY or
# ENCRYPTION_KEY are missing or left at known development defaults.
ENV=development
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
DATABASE_URL=sqlite:///./vault.db
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000

# Session cookie: set COOKIE_SAMESITE=none (HTTPS required) if the frontend
# is served from a different domain than the API in production.
COOKIE_SAMESITE=lax

# Email delivery — Brevo HTTPS API (preferred on cloud hosts like Render's
# free tier, which block outbound SMTP ports). Sender must be verified in
# Brevo; defaults to SMTP_USER when EMAIL_FROM is empty.
BREVO_API_KEY=
EMAIL_FROM=
EMAIL_FROM_NAME=Vaultify

# SMTP fallback (used when BREVO_API_KEY is empty; fine for local dev)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=yash@company.com
SMTP_PASSWORD=xxxx-xxxx-xxxx-xxxx  # 16-character App Password

# Google OAuth2 Credentials
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
```

In development you can omit `SECRET_KEY`/`ENCRYPTION_KEY`; dev-only fallbacks are used (data encrypted with the dev key is only readable with that key — regenerate your vault after switching keys).

---

## 🧪 Verifying the Flow Locally

To test the core app flows in your browser, perform the following sequence:

1. **Sign Up**: Navigate to `http://127.0.0.1:5173/`, select **Create Account**, and register a user account.
2. **Audit Security**: 
   * Add a generic login credential with a weak password (e.g. `12345`).
   * Navigate to the **Security Dashboard** to verify that your Security Score is reduced and the weak password is flagged.
   * Select **Fix** to auto-generate a secure random password and raise your score back to **100%**.
3. **Vault Sharing**:
   * Add a second user to the vault.
   * Click **Share** on any credential card and assign **View Only** access.
   * Log in as the second user and ensure they can see the shared credential but cannot edit or delete it.
