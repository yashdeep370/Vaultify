import urllib.request
import json
import os
import re
import time
import random
import string

BASE_URL = "http://127.0.0.1:8000/api"

def make_request(path, method="GET", data=None, token=None):
    url = f"{BASE_URL}{path}"
    headers = {
        "Content-Type": "application/json"
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
        
    req_data = None
    if data is not None:
        req_data = json.dumps(data).encode("utf-8")
        
    req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as res:
            res_body = res.read().decode("utf-8")
            if res_body:
                return json.loads(res_body)
            return {}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        print(f"HTTP Error {e.code} for {method} {url}: {err_body}")
        raise Exception(err_body)

def get_latest_otp(email):
    emails_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "sent_emails"))
    if not os.path.exists(emails_dir):
        raise Exception(f"Sent emails directory not found at: {emails_dir}")
    files = [f for f in os.listdir(emails_dir) if email in f and "Password_Reset" in f]
    if not files:
        raise Exception(f"No password reset email found for {email}")
    files.sort()
    latest_file = files[-1]
    filepath = os.path.join(emails_dir, latest_file)
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    match = re.search(r'class="otp-box">(\d{6})</div>', content)
    if not match:
        match = re.search(r'\b\d{6}\b', content)
    if not match:
        raise Exception(f"Could not find 6-digit OTP in email content: {content}")
    return match.group(1)

def run_tests():
    timestamp = int(time.time())
    email1 = f"yash_{timestamp}@test.com"
    email2 = f"aman_{timestamp}@test.com"
    password = "password123"
    
    print("==================================================================")
    print("[TEST] STARTING SECUREVAULT END-TO-END SECURITY VERIFICATION TEST")
    print("==================================================================")
    
    # 1. New Account Registration for User 1 and User 2
    print(f"\n1. Registering User 1: {email1}...")
    user1 = make_request("/auth/register", "POST", {
        "name": "Yashdeep Tester",
        "email": email1,
        "password": password,
        "phone_number": "+919999999999"
    })
    assert user1["email"] == email1
    assert user1["phone_number"] == "+919999999999"
    print("[SUCCESS] User 1 registered successfully (with phone number).")
    
    # Verify that a Welcome Email was written in backend/sent_emails/
    emails_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "sent_emails"))
    welcome_files = [f for f in os.listdir(emails_dir) if email1 in f and "Welcome" in f]
    assert len(welcome_files) > 0, "Welcome email was not generated!"
    print(f"[SUCCESS] Welcome email generated for User 1: {welcome_files[-1]}")
    
    print(f"\n2. Registering User 2: {email2}...")
    user2 = make_request("/auth/register", "POST", {
        "name": "Aman Tester",
        "email": email2,
        "password": password,
        "phone_number": "+918888888888"
    })
    assert user2["email"] == email2
    print("[SUCCESS] User 2 registered successfully.")
    
    # 2. Login User 1 and add credential
    print("\n3. Logging in User 1...")
    login1 = make_request("/auth/login", "POST", {
        "email": email1,
        "password": password
    })
    token1 = login1["access_token"]
    assert token1 is not None
    print("[SUCCESS] User 1 logged in successfully.")
    
    print("\n4. Adding credential to User 1's vault...")
    cred = make_request("/vault/credentials", "POST", {
        "website_name": "Google",
        "url": "https://google.com",
        "username": "tester_yash",
        "password": "supersecretpassword",
        "notes": "Google test note",
        "tags": "Work"
    }, token=token1)
    cred_id = cred["id"]
    assert cred["website_name"] == "Google"
    # Responses never include plaintext; verify via the reveal endpoint
    reveal = make_request(f"/vault/credentials/{cred_id}/password", "GET", token=token1)
    assert reveal["password"] == "supersecretpassword"
    print("[SUCCESS] Credential added successfully (password reveal verified).")
    
    # 3. Configure Emergency Access Contact (User 2 is contact, wait_days = 0)
    print(f"\n5. User 1 nominating User 2 ({email2}) as Emergency Contact (Wait: 0 days)...")
    invite = make_request("/emergency/contacts", "POST", {
        "contact_email": email2,
        "contact_phone": "+918888888888",
        "wait_days": 0
    }, token=token1)
    assert invite["contact_email"] == email2
    assert invite["status"] == "pending"
    print("[SUCCESS] Emergency invitation sent.")
    
    # Login User 2
    print("\n6. Logging in User 2...")
    login2 = make_request("/auth/login", "POST", {
        "email": email2,
        "password": password
    })
    token2 = login2["access_token"]
    assert token2 is not None
    
    # User 2 lists emergency contacts
    print("\n7. User 2 listing emergency contacts to find pending request...")
    contacts = make_request("/emergency/contacts", "GET", token=token2)
    incoming = [c for c in contacts if c["owner_email"] == email1]
    assert len(incoming) == 1
    contact_id = incoming[0]["id"]
    assert incoming[0]["status"] == "pending"
    print(f"[SUCCESS] Pending invite found (ID: {contact_id}).")
    
    # User 2 approves invitation
    print("\n8. User 2 approving emergency invitation...")
    approved = make_request(f"/emergency/contacts/{contact_id}/approve", "PUT", token=token2)
    assert approved["status"] == "approved"
    print("[SUCCESS] Invitation approved successfully.")
    
    # User 2 tries to fetch credentials (should not see User 1's Google password yet because access is not claimed)
    print("\n9. User 2 listing credentials (vault must NOT contain User 1's credential)...")
    creds2 = make_request("/vault/credentials", "GET", token=token2)
    assert len(creds2) == 0, f"User 2 should not have access yet! Found: {creds2}"
    print("[SUCCESS] Confirmed: Access is locked prior to claim.")
    
    # User 2 claims emergency access
    print("\n10. User 2 claiming emergency access...")
    claimed = make_request(f"/emergency/contacts/{contact_id}/claim", "POST", token=token2)
    assert claimed["access_requested_at"] is not None
    print("[SUCCESS] Emergency access claimed successfully.")
    
    # Verify that an Emergency Claim alert email was sent to User 1
    claim_files = [f for f in os.listdir(emails_dir) if email1 in f and "Emergency_Access_Claimed" in f]
    assert len(claim_files) > 0, "Emergency Claim email alert not found!"
    clean_filename = claim_files[-1].encode('ascii', 'ignore').decode('ascii')
    print(f"[SUCCESS] Emergency access claim alert email generated: {clean_filename}")
    
    # Since wait_days is 0, the countdown is instantly passed. Let's list credentials for User 2.
    print("\n11. User 2 listing credentials again (wait duration is 0, should see decrypted credential)...")
    creds2 = make_request("/vault/credentials", "GET", token=token2)
    assert len(creds2) == 1, "User 2 should now have decrypted emergency access!"
    assert creds2[0]["website_name"] == "Google"
    assert creds2[0]["password"] is None, "Listings must not include plaintext passwords!"
    assert creds2[0]["permission"] == "emergency"
    reveal2 = make_request(f"/vault/credentials/{creds2[0]['id']}/password", "GET", token=token2)
    assert reveal2["password"] == "supersecretpassword"
    print("[SUCCESS] Success! Emergency credential recovered via reveal endpoint: Google/tester_yash")
    
    # 4. User 1 performs VETO of User 2's active claim
    print("\n12. User 1 vetoing the active emergency claim...")
    veto = make_request(f"/emergency/contacts/{contact_id}/veto", "POST", token=token1)
    assert veto["access_requested_at"] is None
    print("[SUCCESS] User 1 vetoed the claim successfully.")
    
    # User 2 lists credentials again (access should be blocked now)
    print("\n13. User 2 listing credentials post-veto (access should be revoked)...")
    creds2 = make_request("/vault/credentials", "GET", token=token2)
    assert len(creds2) == 0, "Credential still visible after veto!"
    print("[SUCCESS] Confirmed: Access is successfully revoked post-veto.")
    
    # 5. Forgot Password Recovery Flow
    print(f"\n14. Triggering Forgot Password OTP for User 1 ({email1})...")
    forgot_res = make_request("/auth/forgot-password", "POST", {
        "email": email1
    })
    assert forgot_res["status"] == "success"
    
    print("\n15. Retrieving 6-digit OTP from sandbox email log...")
    time.sleep(1) # wait for file io
    otp = get_latest_otp(email1)
    print(f"[SUCCESS] Retrieved OTP from email sandbox: {otp}")
    
    # User 1 resets master password using OTP
    new_password = "newsuperpassword999"
    print(f"\n16. Resetting User 1 password using OTP to: {new_password}...")
    reset_res = make_request("/auth/reset-password", "POST", {
        "email": email1,
        "otp": otp,
        "new_password": new_password
    })
    assert reset_res["status"] == "success"
    print("[SUCCESS] Password reset confirmed.")
    
    # Verify login with new password
    print("\n17. Verifying login with the new master password...")
    login_new = make_request("/auth/login", "POST", {
        "email": email1,
        "password": new_password
    })
    assert login_new["access_token"] is not None
    print("[SUCCESS] Successfully logged in with new password!")
    
    print("\n==================================================================")
    print("ALL SECURITY & RECOVERY VERIFICATION CHECKS PASSED SUCCESSFULLY!")
    print("==================================================================")

if __name__ == "__main__":
    run_tests()
