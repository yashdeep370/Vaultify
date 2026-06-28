import os
import sys
import datetime
# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

# Setup python path to import app modules correctly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine, Base
from app import models, security

def seed_database():
    print("[SEED] Resetting database tables...")
    # Drop and recreate tables to ensure clean slate
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    db: Session = SessionLocal()
    try:
        print("[SEED] Creating mock users...")
        # 1. Create Users
        # User 1: Admin/Owner
        admin_pass = "password123"
        admin_user = models.User(
            name="Yash Admin",
            email="admin@example.com",
            password_hash=security.get_password_hash(admin_pass),
            phone_number="+919999999999",
            is_2fa_enabled=False
        )
        
        # User 2: Emergency Contact
        emergency_user = models.User(
            name="Aman Emergency",
            email="emergency@example.com",
            password_hash=security.get_password_hash("password123"),
            phone_number="+918888888888"
        )
        
        # User 3: Coworker for sharing
        coworker_user = models.User(
            name="John Coworker",
            email="coworker@example.com",
            password_hash=security.get_password_hash("password123"),
            phone_number="+15550199"
        )
        
        db.add_all([admin_user, emergency_user, coworker_user])
        db.commit()
        db.refresh(admin_user)
        db.refresh(emergency_user)
        db.refresh(coworker_user)
        
        print(f"[SEED] Created Users:\n - {admin_user.email} (ID: {admin_user.id})\n - {emergency_user.email} (ID: {emergency_user.id})\n - {coworker_user.email} (ID: {coworker_user.id})")

        print("[SEED] Adding credentials for admin@example.com...")
        # 2. Add Credentials for Admin
        # 2.1. A strong password updated recently
        enc_pass1, nonce1 = security.encrypt_password("sTr0ng#p@ss!99")
        cred_github = models.Credential(
            owner_id=admin_user.id,
            website_name="GitHub",
            url="https://github.com",
            username="yash_dev",
            email="admin@example.com",
            encrypted_password=enc_pass1,
            password_nonce=nonce1,
            notes="Primary developer GitHub key.",
            tags="Work,Dev",
            created_at=datetime.datetime.utcnow(),
            updated_at=datetime.datetime.utcnow()
        )
        
        # 2.2. A weak password
        enc_pass2, nonce2 = security.encrypt_password("123456")
        cred_chase = models.Credential(
            owner_id=admin_user.id,
            website_name="Chase Bank",
            url="https://chase.com",
            username="yash_savings",
            email="admin@example.com",
            encrypted_password=enc_pass2,
            password_nonce=nonce2,
            notes="Savings account - weak password!",
            tags="Finance",
            created_at=datetime.datetime.utcnow(),
            updated_at=datetime.datetime.utcnow()
        )
        
        # 2.3. Reused password A (Netflix)
        enc_pass3, nonce3 = security.encrypt_password("reusedPassword123!")
        cred_netflix = models.Credential(
            owner_id=admin_user.id,
            website_name="Netflix",
            url="https://netflix.com",
            username="yash_movies",
            email="admin@example.com",
            encrypted_password=enc_pass3,
            password_nonce=nonce3,
            notes="Shared streaming account.",
            tags="Entertainment,Personal",
            created_at=datetime.datetime.utcnow(),
            updated_at=datetime.datetime.utcnow()
        )
        
        # 2.4. Reused password B (Hulu)
        enc_pass4, nonce4 = security.encrypt_password("reusedPassword123!")
        cred_hulu = models.Credential(
            owner_id=admin_user.id,
            website_name="Hulu",
            url="https://hulu.com",
            username="yash_hulu",
            email="admin@example.com",
            encrypted_password=enc_pass4,
            password_nonce=nonce4,
            notes="Shared streaming account.",
            tags="Entertainment,Personal",
            created_at=datetime.datetime.utcnow(),
            updated_at=datetime.datetime.utcnow()
        )
        
        # 2.5. An old password updated 120 days ago
        enc_pass5, nonce5 = security.encrypt_password("oldPasscode#908")
        old_date = datetime.datetime.utcnow() - datetime.timedelta(days=120)
        cred_gmail = models.Credential(
            owner_id=admin_user.id,
            website_name="Old Gmail Account",
            url="https://gmail.com",
            username="yash_old_email",
            email="admin@example.com",
            encrypted_password=enc_pass5,
            password_nonce=nonce5,
            notes="Legacy email account - needs password rotation.",
            tags="Personal",
            created_at=old_date,
            updated_at=old_date
        )
        
        # 2.6. Another strong credential (to be shared)
        enc_pass6, nonce6 = security.encrypt_password("Aws-Super-Sec-Key-2026#")
        cred_aws = models.Credential(
            owner_id=admin_user.id,
            website_name="AWS Management Console",
            url="https://aws.amazon.com",
            username="aws_admin_root",
            email="admin@example.com",
            encrypted_password=enc_pass6,
            password_nonce=nonce6,
            notes="Corporate AWS Console root access keys.",
            tags="Work,Dev,Cloud",
            created_at=datetime.datetime.utcnow(),
            updated_at=datetime.datetime.utcnow()
        )
        
        db.add_all([cred_github, cred_chase, cred_netflix, cred_hulu, cred_gmail, cred_aws])
        db.commit()
        db.refresh(cred_aws)
        
        print("[SEED] Credentials seeded successfully.")

        # 3. Share Credential (AWS credential shared with Coworker)
        print(f"[SEED] Sharing AWS credential (ID: {cred_aws.id}) with Coworker (ID: {coworker_user.id})...")
        share_entry = models.Share(
            credential_id=cred_aws.id,
            shared_to_user_id=coworker_user.id,
            permission="view"
        )
        db.add(share_entry)
        
        # 4. Add Emergency Contact (emergency@example.com is User 1's contact)
        print(f"[SEED] Setting up Emergency Contact ({emergency_user.email}) for Owner ({admin_user.email})...")
        emergency_entry = models.EmergencyContact(
            owner_id=admin_user.id,
            contact_email=emergency_user.email,
            contact_phone=emergency_user.phone_number,
            wait_days=3,
            status="approved"
        )
        db.add(emergency_entry)
        
        # 5. Add Activity Logs
        print("[SEED] Generating activity audit logs...")
        logs = [
            models.ActivityLog(user_id=admin_user.id, action="Account registered successfully"),
            models.ActivityLog(user_id=admin_user.id, action="Created credential for GitHub"),
            models.ActivityLog(user_id=admin_user.id, action="Created credential for Chase Bank"),
            models.ActivityLog(user_id=admin_user.id, action="Created credential for Netflix"),
            models.ActivityLog(user_id=admin_user.id, action="Created credential for Hulu"),
            models.ActivityLog(user_id=admin_user.id, action="Created credential for Old Gmail Account"),
            models.ActivityLog(user_id=admin_user.id, action="Created credential for AWS Management Console"),
            models.ActivityLog(user_id=admin_user.id, action=f"Shared credential AWS Management Console with coworker@example.com (view)"),
            models.ActivityLog(user_id=admin_user.id, action=f"Added emergency contact: {emergency_user.email} (Wait: 3d)"),
            models.ActivityLog(user_id=emergency_user.id, action="Account registered successfully"),
            models.ActivityLog(user_id=emergency_user.id, action="Approved emergency contact request from admin@example.com"),
            models.ActivityLog(user_id=coworker_user.id, action="Account registered successfully"),
        ]
        db.add_all(logs)
        db.commit()
        print("[SEED] Successfully seeded all tables!")
        
    except Exception as e:
        db.rollback()
        print(f"[SEED] ERROR: Seeding database failed: {str(e)}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
