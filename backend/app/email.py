import os
import datetime
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from app.config import settings

# Directory for local sandbox email outputs
EMAILS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "sent_emails"))

# Ensure the sent_emails directory exists
os.makedirs(EMAILS_DIR, exist_ok=True)

def generate_html_content(template_name: str, context: dict) -> str:
    """
    Generates premium HTML content for various security/alert templates.
    """
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Common HTML header and base styling
    header = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Vaultify Alert</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #090d16; color: #f3f4f6; margin: 0; padding: 20px; }}
            .container {{ max-width: 600px; margin: 0 auto; background: rgba(30, 41, 59, 0.7); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 16px; padding: 30px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }}
            .logo {{ color: #38bdf8; font-size: 24px; font-weight: bold; margin-bottom: 20px; text-align: center; letter-spacing: 1px; }}
            h1 {{ font-size: 20px; color: #ffffff; border-bottom: 1px solid rgba(255, 255, 255, 0.1); padding-bottom: 10px; margin-top: 0; }}
            p {{ font-size: 14px; line-height: 1.6; color: #cbd5e1; }}
            .otp-box {{ background: #1e293b; border: 1px dashed #38bdf8; border-radius: 12px; padding: 15px; text-align: center; font-size: 28px; font-weight: bold; letter-spacing: 5px; color: #38bdf8; margin: 20px 0; font-family: monospace; }}
            .detail-list {{ background: rgba(9, 13, 22, 0.4); border-radius: 12px; padding: 15px; margin: 15px 0; border: 1px solid rgba(255, 255, 255, 0.04); }}
            .detail-item {{ display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid rgba(255, 255, 255, 0.03); font-size: 13px; }}
            .detail-item:last-child {{ border-bottom: none; }}
            .detail-label {{ color: #64748b; font-weight: 600; }}
            .detail-value {{ color: #e2e8f0; font-family: monospace; }}
            .btn {{ display: inline-block; padding: 10px 20px; background: linear-gradient(90deg, #38bdf8, #6366f1); border-radius: 8px; color: #ffffff; text-decoration: none; font-weight: bold; text-align: center; font-size: 13px; margin-top: 15px; }}
            .footer {{ font-size: 11px; color: #64748b; text-align: center; margin-top: 30px; border-top: 1px solid rgba(255, 255, 255, 0.05); padding-top: 15px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="logo">🔒 VAULTIFY</div>
    """
    
    footer = f"""
            <div class="footer">
                This is an automated security notification regarding your Vaultify account.<br>
                Generated at {now_str}
            </div>
        </div>
    </body>
    </html>
    """

    content = ""
    
    if template_name == "welcome":
        content = f"""
        <h1>Welcome to Vaultify, {context.get('name', 'User')}!</h1>
        <p>Your secure, zero-knowledge credential container has been successfully provisioned.</p>
        <p>You can now start storing website logins, encrypting credentials, and configuring secure sharing relationships.</p>
        <div class="detail-list">
            <div class="detail-item">
                <span class="detail-label">Registered Name:</span>
                <span class="detail-value">{context.get('name')}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label">Login ID:</span>
                <span class="detail-value">{context.get('email')}</span>
            </div>
        </div>
        <p>Make sure you do not forget your master password. It derives the encryption key for all your credentials and cannot be recovered if lost!</p>
        """
        
    elif template_name == "forgot_password":
        content = f"""
        <h1>Master Password Reset Request</h1>
        <p>We received a request to reset the master password for your Vaultify container.</p>
        <p>Use the following 6-digit verification code (OTP) to finalize your password change. This code is valid for 15 minutes.</p>
        <div class="otp-box">{context.get('otp')}</div>
        <p>If you did not request this code, you can safely ignore this alert. Your credentials remain securely encrypted.</p>
        """
        
    elif template_name == "password_changed":
        content = f"""
        <h1>Master Password Changed Successfully</h1>
        <p>This is a security alert to confirm that the master password for your Vaultify container was updated.</p>
        <div class="detail-list">
            <div class="detail-item">
                <span class="detail-label">Ip Address:</span>
                <span class="detail-value">{context.get('ip', 'Unknown')}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label">User Agent:</span>
                <span class="detail-value">{context.get('user_agent', 'Unknown')}</span>
            </div>
        </div>
        <p><strong>If you did not perform this change, please contact support immediately! Your vault security may be compromised.</strong></p>
        """
        
    elif template_name == "security_alert_login":
        content = f"""
        <h1>New Location / Device Login Warning</h1>
        <p>We detected a login into your Vaultify container from a new location or device.</p>
        <div class="detail-list">
            <div class="detail-item">
                <span class="detail-label">Email:</span>
                <span class="detail-value">{context.get('email')}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label">IP Address:</span>
                <span class="detail-value">{context.get('ip')}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label">User Agent:</span>
                <span class="detail-value">{context.get('user_agent')}</span>
            </div>
        </div>
        <p>If this was you, no action is needed. If this login was unexpected, we recommend changing your master password immediately and audit active sharing entries.</p>
        """
        
    elif template_name == "shared_credential":
        content = f"""
        <h1>Credential Shared with You</h1>
        <p>User <strong>{context.get('owner_name')}</strong> ({context.get('owner_email')}) has shared account credentials with you!</p>
        <div class="detail-list">
            <div class="detail-item">
                <span class="detail-label">Service:</span>
                <span class="detail-value">{context.get('website_name')}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label">Username:</span>
                <span class="detail-value">{context.get('username')}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label">Permission Level:</span>
                <span class="detail-value" style="color: #fbbf24;">{context.get('permission', 'view').upper()}</span>
            </div>
        </div>
        <p>Log into your dashboard to access these shared credentials directly inside your vault container.</p>
        """
        
    elif template_name == "emergency_claim":
        content = f"""
        <h1>🚨 ALERT: Emergency Vault Claim Initiated</h1>
        <p>Emergency Contact <strong>{context.get('contact_email')}</strong> has initiated an emergency recovery claim to access your Vaultify container.</p>
        <div class="detail-list">
            <div class="detail-item">
                <span class="detail-label">Contact Name/Email:</span>
                <span class="detail-value">{context.get('contact_email')}</span>
            </div>
            <div class="detail-item">
                <span class="detail-label">Security Wait Period:</span>
                <span class="detail-value" style="color: #ef4444;">{context.get('wait_days')} Days</span>
            </div>
        </div>
        <p>If you are active and wish to reject this claim, simply log into your dashboard and click <strong>"Veto / Reject Claim"</strong>. Logging in will immediately stop this recovery countdown.</p>
        <p>If you take no action, access to your vault passwords will be granted to {context.get('contact_email')} after the waiting period expires.</p>
        """
        
    else:
        content = f"<h1>Security Notification</h1><p>{str(context)}</p>"
        
    return header + content + footer

def _send_via_brevo(to_email: str, subject: str, html_content: str) -> bool:
    """
    Sends the email through Brevo's HTTPS API (port 443). Used when
    BREVO_API_KEY is configured — cloud hosts like Render's free tier block
    outbound SMTP ports, but HTTPS always works.
    Returns True on success.
    """
    import httpx

    sender_email = settings.EMAIL_FROM or settings.SMTP_USER
    if not sender_email:
        print("[ERROR] [Email Brevo] No sender address configured (set EMAIL_FROM or SMTP_USER).")
        return False

    try:
        res = httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": settings.BREVO_API_KEY,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={
                "sender": {"name": settings.EMAIL_FROM_NAME, "email": sender_email},
                "to": [{"email": to_email}],
                "subject": subject,
                "htmlContent": html_content,
            },
            timeout=15,
        )
        if res.status_code in (200, 201, 202):
            print(f"[Email Brevo] Dispatched email notification to {to_email} successfully")
            return True
        print(f"[ERROR] [Email Brevo] API returned {res.status_code}: {res.text}")
        return False
    except Exception as e:
        print(f"[ERROR] [Email Brevo] Failed to dispatch email to {to_email}: {str(e)}")
        return False

def send_email_notification(to_email: str, subject: str, template_name: str, context: dict):
    """
    Constructs and sends an email.
    Writes the email to local directory sent_emails/ as HTML for validation.
    Routes real delivery through the Brevo HTTPS API when BREVO_API_KEY is
    set, otherwise falls back to SMTP if credentials are present.
    """
    html_content = generate_html_content(template_name, context)

    # 1. Save to local folder sandbox
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_subject = subject.replace(" ", "_").replace(":", "").replace("/", "")
    filename = f"{timestamp}_{to_email}_{safe_subject}.html"
    filepath = os.path.join(EMAILS_DIR, filename)

    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"[Email Sandbox] Written email alert to: file:///{filepath.replace(os.sep, '/')}")
    except Exception as e:
        print(f"[ERROR] Failed to write email to sandbox log: {str(e)}")

    # 2. Prefer the Brevo HTTPS API when configured
    if settings.BREVO_API_KEY:
        if _send_via_brevo(to_email, subject, html_content):
            return
        # Delivery failed — fall through and let SMTP try as a last resort

    # 3. Check for SMTP keys to route real emails
    smtp_host = settings.SMTP_HOST
    smtp_port = settings.SMTP_PORT
    smtp_user = settings.SMTP_USER
    smtp_pass = settings.SMTP_PASSWORD
    
    if smtp_host and smtp_port and smtp_user and smtp_pass:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = smtp_user
            msg["To"] = to_email
            
            part = MIMEText(html_content, "html")
            msg.attach(part)
            
            # Use SSL/TLS
            port = int(smtp_port)
            if port == 465:
                server = smtplib.SMTP_SSL(smtp_host, port)
            else:
                server = smtplib.SMTP(smtp_host, port)
                server.starttls()
                
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, to_email, msg.as_string())
            server.quit()
            print(f"[Email SMTP] Dispatched email notification to {to_email} successfully")
        except Exception as e:
            print(f"[ERROR] [Email SMTP] Failed to dispatch real SMTP email to {to_email}: {str(e)}")
