import json
import hashlib
from app import models

def test_register_user(client):
    response = client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "password123",
        "phone_number": "+1234567890"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["name"] == "Test User"
    assert "password_hash" not in data

def test_register_duplicate_email(client):
    # First registration
    client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "password123"
    })
    
    # Duplicate email registration
    response = client.post("/api/auth/register", json={
        "name": "Duplicate User",
        "email": "test@example.com",
        "password": "password456"
    })
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]

def test_login_success(client):
    client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "password123"
    })
    
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "password123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["email"] == "test@example.com"

def test_login_invalid_credentials(client):
    client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "password123"
    })
    
    response = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "wrongpassword"
    })
    assert response.status_code == 400
    assert "Incorrect email or password" in response.json()["detail"]

def test_credential_vault_operations(client):
    # Register and login
    client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "password123"
    })
    login_res = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "password123"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Create credential
    create_res = client.post("/api/vault/credentials", json={
        "website_name": "Google",
        "url": "https://google.com",
        "username": "tester",
        "password": "supersecretpassword123",
        "notes": "Testing note",
        "tags": "Work"
    }, headers=headers)
    assert create_res.status_code == 201
    cred_id = create_res.json()["id"]
    
    # 2. List credentials: bulk listings must NOT contain plaintext passwords
    list_res = client.get("/api/vault/credentials", headers=headers)
    assert list_res.status_code == 200
    credentials = list_res.json()
    assert len(credentials) == 1
    assert credentials[0]["website_name"] == "Google"
    assert credentials[0]["password"] is None

    # 2b. Reveal the password on demand
    reveal_res = client.get(f"/api/vault/credentials/{cred_id}/password", headers=headers)
    assert reveal_res.status_code == 200
    assert reveal_res.json()["password"] == "supersecretpassword123"

    # 3. Update credential
    update_res = client.put(f"/api/vault/credentials/{cred_id}", json={
        "website_name": "Google Updated",
        "password": "newpassword456"
    }, headers=headers)
    assert update_res.status_code == 200
    assert update_res.json()["website_name"] == "Google Updated"

    # 4. List again to verify update, and reveal the rotated password
    list_res2 = client.get("/api/vault/credentials", headers=headers)
    assert list_res2.json()[0]["website_name"] == "Google Updated"
    assert list_res2.json()[0]["password"] is None
    reveal_res2 = client.get(f"/api/vault/credentials/{cred_id}/password", headers=headers)
    assert reveal_res2.json()["password"] == "newpassword456"
    
    # 5. Delete credential
    delete_res = client.delete(f"/api/vault/credentials/{cred_id}", headers=headers)
    assert delete_res.status_code == 200
    
    # 6. Verify empty vault
    list_res3 = client.get("/api/vault/credentials", headers=headers)
    assert len(list_res3.json()) == 0

def test_otp_hashing_and_password_reset(client, db_session):
    # Register user
    client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "test@example.com",
        "password": "password123"
    })
    
    # Request password reset OTP
    forgot_res = client.post("/api/auth/forgot-password", json={
        "email": "test@example.com"
    })
    assert forgot_res.status_code == 200
    assert forgot_res.json()["status"] == "success"
    
    # Access the database to retrieve the stored password reset entry
    reset_entry = db_session.query(models.PasswordReset).filter(
        models.PasswordReset.email == "test@example.com"
    ).first()
    assert reset_entry is not None
    assert reset_entry.is_used is False
    # Confirms that the OTP is stored hashed (length 64 hex characters)
    assert len(reset_entry.otp) == 64
    
    # In order to simulate reset, we read the generated email in local folder to get raw OTP,
    # or since we are seeding the database we can find the matching raw OTP. But wait, how do we know the raw OTP?
    # Actually, we can check if it matches by generating a loop or looking at files.
    # Alternatively, since we have db_session, we can temporarily grab the raw OTP value from the written email files.
    # Let's inspect sent_emails to find the OTP code.
    import os, re
    emails_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sent_emails")
    email_files = [f for f in os.listdir(emails_dir) if "test@example.com" in f and "Reset" in f]
    assert len(email_files) > 0
    email_files.sort()
    latest_file = email_files[-1]
    with open(os.path.join(emails_dir, latest_file), "r", encoding="utf-8") as f:
        content = f.read()
    match = re.search(r'\b\d{6}\b', content)
    assert match is not None
    raw_otp = match.group(0)
    
    # Confirm hashing verification matches
    assert hashlib.sha256(raw_otp.encode("utf-8")).hexdigest() == reset_entry.otp
    
    # Reset password using raw OTP
    reset_res = client.post("/api/auth/reset-password", json={
        "email": "test@example.com",
        "otp": raw_otp,
        "new_password": "newsuperpassword999"
    })
    assert reset_res.status_code == 200
    assert reset_res.json()["status"] == "success"
    
    # Verify login with new password
    login_res = client.post("/api/auth/login", json={
        "email": "test@example.com",
        "password": "newsuperpassword999"
    })
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()

def test_old_tokens_revoked_after_password_reset(client, db_session):
    client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "revoke@example.com",
        "password": "password123"
    })
    login_res = client.post("/api/auth/login", json={
        "email": "revoke@example.com",
        "password": "password123"
    })
    old_token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {old_token}"}
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    # Reset the password via OTP
    client.post("/api/auth/forgot-password", json={"email": "revoke@example.com"})
    reset_entry = db_session.query(models.PasswordReset).filter(
        models.PasswordReset.email == "revoke@example.com"
    ).first()
    import os, re
    emails_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sent_emails")
    email_files = sorted(f for f in os.listdir(emails_dir) if "revoke@example.com" in f and "Reset" in f)
    with open(os.path.join(emails_dir, email_files[-1]), "r", encoding="utf-8") as f:
        raw_otp = re.search(r'\b\d{6}\b', f.read()).group(0)
    reset_res = client.post("/api/auth/reset-password", json={
        "email": "revoke@example.com",
        "otp": raw_otp,
        "new_password": "brandnewpassword1"
    })
    assert reset_res.status_code == 200

    # The pre-reset token must no longer authenticate
    assert client.get("/api/auth/me", headers=headers).status_code == 401

def test_login_rate_limited(client):
    client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "bruteforce@example.com",
        "password": "password123"
    })
    # Exhaust the 10-attempt window with bad passwords
    for _ in range(10):
        res = client.post("/api/auth/login", json={
            "email": "bruteforce@example.com",
            "password": "wrongpassword"
        })
        assert res.status_code == 400
    # 11th attempt is throttled
    res = client.post("/api/auth/login", json={
        "email": "bruteforce@example.com",
        "password": "wrongpassword"
    })
    assert res.status_code == 429

def test_login_sets_httponly_cookie(client):
    client.post("/api/auth/register", json={
        "name": "Test User",
        "email": "cookie@example.com",
        "password": "password123"
    })
    login_res = client.post("/api/auth/login", json={
        "email": "cookie@example.com",
        "password": "password123"
    })
    set_cookie = login_res.headers.get("set-cookie", "")
    assert "vault_session=" in set_cookie
    assert "HttpOnly" in set_cookie
    # Cookie-only auth works without a bearer header (TestClient keeps cookies)
    me_res = client.get("/api/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "cookie@example.com"
