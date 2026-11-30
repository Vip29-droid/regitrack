import os
import re
import smtplib

from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()


def send_request_status_email(
    recipient,
    student_name,
    reference_number,
    document_name,
    status,
    remarks=None
):
    try:
        sender = os.getenv("MAIL_USERNAME")
        password = os.getenv("MAIL_PASSWORD")

        if not sender or not password:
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

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
            smtp.login(sender, password)
            smtp.send_message(email)

        print(f"Email sent to {recipient}")
        return True

    except Exception as e:
        print("Email sending error:", e)
        return False



def send_welcome_email(recipient, student_name):
    try:
        sender = os.getenv("MAIL_USERNAME")
        password = os.getenv("MAIL_PASSWORD")

        if not sender or not password:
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

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
            smtp.login(sender, password)
            smtp.send_message(email)

        print(f"Welcome email sent to {recipient}")
        return True

    except Exception as e:
        print("Welcome email error:", e)
        return False


def send_role_change_email(
    recipient,
    full_name,
    old_role,
    new_role,
    changed_by
):
    try:
        sender = os.getenv("MAIL_USERNAME")
        password = os.getenv("MAIL_PASSWORD")

        if not sender or not password:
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

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
            smtp.login(sender, password)
            smtp.send_message(email)

        print(f"Role change email sent to {recipient}")
        return True

    except Exception as e:
        print("Role change email error:", e)
        return False


def send_test_email(receiver, subject, message):
    try:
        sender = os.getenv("MAIL_USERNAME")
        password = os.getenv("MAIL_PASSWORD")

        if not sender or not password:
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

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
            smtp.login(sender, password)
            smtp.send_message(email)

        print(f"Test email sent to {receiver}")
        return True, "Test email sent successfully."

    except Exception as e:
        print("Test email sending error:", e)
        return False, "Failed to send test email. Please check your SMTP configuration."