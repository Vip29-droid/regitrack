import json
import os
import re
import smtplib
import urllib.error
import urllib.request

from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def _sender_address():
    """Address the emails come from: MAIL_FROM (Brevo) or MAIL_USERNAME (Gmail)."""
    return os.getenv("MAIL_FROM") or os.getenv("MAIL_USERNAME")


def _mail_configured():
    """True when either Brevo (web API) or Gmail (SMTP) is set up."""
    if os.getenv("BREVO_API_KEY") and os.getenv("MAIL_FROM"):
        return True
    return bool(os.getenv("MAIL_USERNAME") and os.getenv("MAIL_PASSWORD"))


def _send_with_brevo(email):
    """Send through Brevo's HTTPS API. Works on hosts that block SMTP ports."""
    text_part = email.get_body(preferencelist=("plain",))
    html_part = email.get_body(preferencelist=("html",))

    payload = {
        "sender": {
            "email": os.getenv("MAIL_FROM"),
            "name": os.getenv("MAIL_FROM_NAME", "RegiTrack"),
        },
        "to": [{"email": email["To"]}],
        "subject": email["Subject"],
    }
    if text_part is not None:
        payload["textContent"] = text_part.get_content()
    if html_part is not None:
        payload["htmlContent"] = html_part.get_content()

    request = urllib.request.Request(
        BREVO_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "api-key": os.getenv("BREVO_API_KEY"),
            "content-type": "application/json",
            "accept": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=15):
            return
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"Brevo error {error.code}: {detail}") from None


def _deliver(email):
    """Send one EmailMessage using Brevo if configured, otherwise Gmail SMTP."""
    if os.getenv("BREVO_API_KEY") and os.getenv("MAIL_FROM"):
        _send_with_brevo(email)
        return

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
        smtp.login(os.getenv("MAIL_USERNAME"), os.getenv("MAIL_PASSWORD"))
        smtp.send_message(email)


def send_request_status_email(
    recipient,
    student_name,
    reference_number,
    document_name,
    status,
    remarks=None
):
    try:
        sender = _sender_address()

        if not _mail_configured():
            print("Email configuration is missing.")
            return False

        if not recipient or not re.match(
            r"^[^@\s]+@[^@\s]+\.[^@\s]+$", recipient
        ):
            print("Invalid student email address.")
            return False

        subject = f"REGITRACK - Request {status}"

        message_body = f"""
Hello {student_name},

Your document request has been updated.

Reference Number: {reference_number}
Document: {document_name}
Current Status: {status}

"""

        if status == "Ready for Pickup":
            message_body += """
Your document is ready for pickup.
Please visit the Registrar's Office and present your QR code.
"""

        elif status == "Rejected":
            message_body += f"""
Your document request has been rejected.

Reason:
{remarks or 'No reason provided.'}
"""

        elif status == "Processing":
            message_body += """
Your request is now being reviewed by the Registrar.
"""

        elif status == "Released":
            message_body += """
Your requested document has been successfully released.
"""

        elif status == "Submitted":
            message_body += """
Your document request has been successfully submitted.

The Registrar's Office will review your request.
You can monitor its progress through your REGITRACK account.
"""

        message_body += """

Thank you for using REGITRACK.

Registrar's Office
REGITRACK
"""

        email = EmailMessage()
        email["Subject"] = subject
        email["From"] = sender
        email["To"] = recipient
        email.set_content(message_body)

        _deliver(email)

        print(f"Email sent to {recipient}")
        return True

    except Exception as e:
        print("Email sending error:", e)
        return False



def send_welcome_email(recipient, student_name):
    try:
        sender = _sender_address()

        if not _mail_configured():
            print("Email configuration is missing.")
            return False

        if not recipient or not re.match(
            r"^[^@\s]+@[^@\s]+\.[^@\s]+$", recipient
        ):
            print("Invalid student email address.")
            return False

        email = EmailMessage()
        email["Subject"] = "Welcome to REGITRACK!"
        email["From"] = sender
        email["To"] = recipient

        email.set_content(f"""
Hello {student_name},

Welcome to REGITRACK!

Your student account has been successfully created.

You can now log in to REGITRACK to submit document requests
and monitor their status.

Thank you for using REGITRACK.

Registrar's Office
REGITRACK
""")

        _deliver(email)

        print(f"Welcome email sent to {recipient}")
        return True

    except Exception as e:
        print("Welcome email error:", e)
        return False


def send_staff_welcome_email(recipient, full_name, role_name, temporary_password):
    try:
        sender = _sender_address()

        if not _mail_configured():
            print("Email configuration is missing.")
            return False

        if not recipient or not re.match(
            r"^[^@\s]+@[^@\s]+\.[^@\s]+$", recipient
        ):
            print("Invalid email address.")
            return False

        email = EmailMessage()
        email["Subject"] = "Welcome to REGITRACK - Your Account Has Been Created"
        email["From"] = sender
        email["To"] = recipient

        email.set_content(f"""
Hello {full_name},

Welcome to REGITRACK!

Your account has been successfully created by the system administrator.

Account Details:
Name: {full_name}
Email: {recipient}
Role: {role_name}
Temporary Password: {temporary_password}

You may now log in to REGITRACK using your email address and temporary password.

For security, please change your password after logging in.

Regards,
REGITRACK Administration
""")

        _deliver(email)

        print(f"Staff welcome email sent to {recipient}")
        return True

    except Exception as e:
        print("Staff welcome email error:", e)
        return False


def send_role_change_email(
    recipient,
    full_name,
    old_role,
    new_role,
    changed_by
):
    try:
        sender = _sender_address()

        if not _mail_configured():
            print("Email configuration is missing.")
            return False

        if not recipient or not re.match(
            r"^[^@\s]+@[^@\s]+\.[^@\s]+$", recipient
        ):
            print("Invalid recipient email address.")
            return False

        email = EmailMessage()
        email["Subject"] = "REGITRACK - Account Role Updated"
        email["From"] = sender
        email["To"] = recipient

        email.set_content(f"""
Hello {full_name},

This is to inform you that your REGITRACK account role has been changed.

Previous Role: {old_role}
New Role: {new_role}

Changed by: {changed_by}

If you have questions about this change, please contact the system administrator.

Thank you,
REGITRACK Administration
""")

        _deliver(email)

        print(f"Role change email sent to {recipient}")
        return True

    except Exception as e:
        print("Role change email error:", e)
        return False


def send_test_email(receiver, subject, message):
    try:
        sender = _sender_address()

        if not _mail_configured():
            print("Email configuration is missing.")
            return False, "Email configuration is missing."

        if not receiver or not re.match(
            r"^[^@\s]+@[^@\s]+\.[^@\s]+$", receiver
        ):
            print("Invalid recipient email address.")
            return False, "Invalid recipient email address."

        if not subject or not message:
            print("Email subject or message is empty.")
            return False, "Subject and message are required."

        email = EmailMessage()
        email["Subject"] = subject
        email["From"] = sender
        email["To"] = receiver
        email.set_content(message)

        _deliver(email)

        print(f"Test email sent to {receiver}")
        return True, "Test email sent successfully."

    except Exception as e:
        print("Test email sending error:", e)
        return False, "Failed to send test email. Please check your email configuration."



def send_password_reset_code(
    recipient,
    student_name,
    verification_code,
    expires_minutes=10
):
    try:
        sender = _sender_address()

        if not _mail_configured():
            print("Email configuration is missing.")
            return False

        if not recipient or not re.match(
            r"^[^@\s]+@[^@\s]+\.[^@\s]+$", recipient
        ):
            print("Invalid student email address.")
            return False

        if not verification_code:
            print("Verification code is missing.")
            return False

        email = EmailMessage()
        email["Subject"] = "REGITRACK - Password Reset Verification Code"
        email["From"] = sender
        email["To"] = recipient

        email.set_content(f"""
Hello {student_name},

We received a request to reset your REGITRACK student account password.

Your 6-digit verification code is:

{verification_code}

This code will expire in {expires_minutes} minutes.

Enter this code on the REGITRACK Forgot Password page to verify
your identity and create a new password.

IMPORTANT:
- Do not share this verification code with anyone.
- If you did not request a password reset, you can safely ignore this email.
- You can request another code if your current code expires.

Thank you,

Registrar's Office
REGITRACK
""")

        _deliver(email)

        print(f"Password reset code sent to {recipient}")
        return True

    except Exception as e:
        print("Password reset email error:", e)
        return False



def send_password_changed_email(recipient, student_name):
    try:
        sender = _sender_address()

        if not _mail_configured():
            print("Email configuration is missing.")
            return False

        email = EmailMessage()
        email["Subject"] = "REGITRACK - Password Successfully Changed"
        email["From"] = sender
        email["To"] = recipient

        email.set_content(f"""
Hello {student_name},

Your REGITRACK student account password has been successfully changed.

If you made this change, no further action is needed.

If you did not change your password, please contact the Registrar's Office immediately.

For your security, never share your password or verification codes with anyone.

Thank you,

Registrar's Office
REGITRACK
""")

        _deliver(email)

        print(f"Password change confirmation sent to {recipient}")
        return True

    except Exception as e:
        print("Password change email error:", e)
        return False
