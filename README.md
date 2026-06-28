# Vaultify — Cinematic Credential Vault

Vaultify is an ultra-secure, premium, and glassmorphic Credential Manager. It secures sensitive accounts with zero-knowledge architecture, utilizing AES-256-GCM encryption client-safe interfaces, multi-factor authentication (2FA), activity logging, secure resource sharing, security dashboards, emergency recovery, and Google OAuth2 integration.

---

## 🚀 Key Features

* **Zero-Knowledge Encryption**: Sensitive data is encrypted before storage using standard AES-256-GCM encryption keys.
* **Premium Glassmorphic UI**: Sleek, modern, and dark-themed React SPA styled with Tailwind CSS and premium micro-interactions.
* **Two-Factor Authentication (2FA)**: High-security enrollment with TOTP codes compatible with Google Authenticator, Duo, etc.
* **Security Auditing Dashboard**: Scans all credentials for password strength, aging, and duplication to generate a live Security Score.
* **Granular Shared Vaults**: Securely share login credentials with trusted colleagues under View-Only or Co-Owner permissions.
* **Emergency Custody Access**: Nominate emergency contacts who can request claim access to your vault after a customizable fallback waiting period (vetoable by the owner).
* **Google OAuth2 Integration**: Instant register and login through Google workspace accounts.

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

Create a `.env` file in the `backend/` directory to configure credentials:

```ini
# JWT configuration
SECRET_KEY=super_secret_jwt_signing_key_change_me_in_production
JWT_SECRET_KEY=super_secret_jwt_signing_key_change_me_in_production

# Encryption keys
ENCRYPTION_KEY=c3VwZXJfc2VjcmV0X21hc3Rlcl9rZXlfMzJieXRlcyE=
VAULT_ENCRYPTION_KEY=c3VwZXJfc2VjcmV0X21hc3Rlcl9rZXlfMzJieXRlcyE=

# Environment and hosts
ENV=development
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
DATABASE_URL=sqlite:///./vault.db
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000

# SMTP/Email configuration (Google Workspace / Gmail defaults)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=yash@company.com
SMTP_PASSWORD=xxxx-xxxx-xxxx-xxxx  # 16-character App Password

# Google OAuth2 Credentials
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
```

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
