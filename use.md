# How to Run and Use Secure Credential Vault

Follow these instructions to start and run the application locally.

---

## Prerequisites
Ensure you have the following installed on your system:
- **Python 3.12+**
- **Node.js v20+**
- **npm** or another package manager

---

## 1. Running the Backend (FastAPI)

The backend is built with FastAPI and runs on Python. It handles database transactions (via SQLite) and executes **AES-256-GCM** encryption.

### Step 1: Open a terminal inside the backend directory
Navigate to `/backend`:
```bash
cd backend
```

### Step 2: Set up the virtual environment (if not already done)
```powershell
python -m venv venv
.\venv\Scripts\activate
```

### Step 3: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Run the server
Start the Uvicorn local server:
```powershell
.\venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- The backend API will be live at: **`http://127.0.0.1:8000/`**
- Interactive Swagger docs will be available at: **`http://127.0.0.1:8000/docs`**

### Real Email & SMTP Setup (Gmail)
By default, emails are written locally to `/backend/sent_emails/` as HTML files. To send real emails to your Gmail/Email:
1. Open the [backend/.env](file:///c:/Users/KIIT0001/Desktop/Password%20Manager/backend/.env) file.
2. Set `SMTP_USER` to your Gmail address (e.g., `yash@gmail.com`).
3. Set `SMTP_PASSWORD` to a Google App Password:
   - Go to your [Google Account Settings](https://myaccount.google.com/security).
   - Ensure **2-Step Verification** is enabled.
   - Search for **App passwords** at the top search bar.
   - Create a new App Password named `SecureVault`.
   - Copy the 16-character code generated and paste it as `SMTP_PASSWORD`.
4. Restart the FastAPI server. All OTPs and notifications will now arrive in your real email inbox!

---

## 2. Running the Frontend (Vite + React)

The frontend is a TypeScript React application styled with glassmorphic layouts using Tailwind CSS.

### Step 1: Open a terminal inside the frontend directory
Navigate to `/frontend`:
```bash
cd frontend
```

### Step 2: Install node dependencies
```bash
npm install
```

### Step 3: Start the Vite development server
```bash
npm run dev -- --host 127.0.0.1
```
- The frontend dashboard will be live at: **`http://127.0.0.1:5173/`**

---

## 3. End-to-End Verification Scenario

To test the application flow, follow these manual steps in your browser:

1. **Register User A (`yash@company.com`)**:
   - Open `http://127.0.0.1:5173/` in your browser.
   - Click **Create Account** and fill in the details.
   - Click **Create Account** to register, then login on redirection.
   
2. **Add a Weak Password**:
   - Click **Add Credential** and create a login for `GitHub` using password `weakpwd`.
   - Go to the **Security Dashboard** on the sidebar to check that the score dropped and flags the GitHub credential.
   
3. **Fix and Strengthen**:
   - Click **Fix** next to the weak password row.
   - Click the **Gen** button to open the Password Generator.
   - Adjust configurations and click **Use This Password**.
   - Click **Save Changes** and check that the Security Dashboard returns to **100%**.

4. **Register User B (`aman@company.com`)**:
   - Log out of Yash's account.
   - Create a second account for Aman.
   
5. **Share credentials**:
   - Log back in as Yashdeep (`yash@company.com`).
   - Click the **Share** button on the GitHub credential card.
   - Enter `aman@company.com` and select **View Only** permission.
   
6. **Verify Shared Permissions**:
   - Log out and log back in as Aman.
   - You will see the shared GitHub account in Aman's vault with a **READ-ONLY** badge. All edit, delete, and sharing buttons are disabled.
