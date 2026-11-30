from db_connection import get_connection
from backend.email_service import send_request_status_email


# =====================================
# CREATE IN-APP NOTIFICATION
# =====================================

def create_request_notification(user_id, request_id, title, message):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO notifications (
                user_id,
                request_id,
                title,
                message,
                is_read,
                created_at
            )
            VALUES (%s, %s, %s, %s, 0, NOW())
        """, (user_id, request_id, title, message))

        connection.commit()
        return True

    except Exception as e:
        if connection:
            connection.rollback()

        print("Notification error:", e)
        return False

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =====================================
# GET STUDENT AND REQUEST DETAILS
# =====================================

def get_request_email_details(request_id):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                u.user_id,
                u.email,
                u.full_name AS student_name,
                dr.reference_number,
                d.document_name
            FROM document_requests dr
            INNER JOIN students s
                ON dr.student_id = s.student_id
            INNER JOIN users u
                ON s.user_id = u.user_id
            INNER JOIN documents d
                ON dr.document_id = d.document_id
            WHERE dr.request_id = %s
            LIMIT 1
        """, (request_id,))

        return cursor.fetchone()

    except Exception as e:
        print("Email details error:", e)
        return None

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =====================================
# NOTIFY STUDENT ABOUT REQUEST STATUS
# =====================================

def notify_student_request_status(request_id, status, remarks=None):

    details = get_request_email_details(request_id)

    if not details:
        print("Unable to retrieve student notification details.")
        return False

    user_id = details["user_id"]
    recipient = details["email"]
    student_name = details["student_name"]
    reference_number = details["reference_number"]
    document_name = details["document_name"]

    # =====================================
    # NOTIFICATION MESSAGE
    # =====================================

    if status == "Submitted":
        title = f"{document_name} request submitted"
        message = (
            f"Your request for {document_name} has been successfully submitted. "
            f"Reference Number: {reference_number}. "
            f"Please wait for the Registrar's review."
        )

    elif status == "Processing":
        title = f"{document_name} is processing"
        message = (
            f"Your request for {document_name} is now being processed."
        )

    elif status == "Ready for Pickup":
        title = f"{document_name} is ready"
        message = (
            f"Your {document_name} is ready for pickup. "
            f"Please present your QR code at the Registrar's Office."
        )

    elif status == "Rejected":
        title = f"{document_name} was rejected"
        message = (
            f"Your request for {document_name} was rejected. "
            f"Reason: {remarks or 'No reason provided.'}"
        )

    elif status == "Released":
        title = f"{document_name} was released"
        message = (
            f"Your requested {document_name} has been successfully released."
        )

    else:
        title = f"Request {status}"
        message = (
            f"Your request for {document_name} has been updated to {status}."
        )

    # =====================================
    # SAVE IN-APP NOTIFICATION
    # =====================================

    create_request_notification(
        user_id,
        request_id,
        title,
        message
    )

    # =====================================
    # SEND EMAIL
    # =====================================

    email_sent = False

    if recipient:
        email_sent = send_request_status_email(
            recipient=recipient,
            student_name=student_name,
            reference_number=reference_number,
            document_name=document_name,
            status=status,
            remarks=remarks
        )

    if not email_sent:
        print("System notification saved, but email was not sent.")

    return True




from db_connection import get_connection


def get_student_notifications(user_id):
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                notification_id,
                user_id,
                request_id,
                title,
                message,
                is_read,
                created_at
            FROM notifications
            WHERE user_id = %s
            ORDER BY created_at DESC
        """, (user_id,))

        notifications = cursor.fetchall()

        cursor.close()

        unread_count = sum(
            1 for notification in notifications
            if not notification["is_read"]
        )

        return {
            "notifications": notifications,
            "unread_count": unread_count
        }, None

    except Exception as e:
        print("GET STUDENT NOTIFICATIONS ERROR:", repr(e))
        return None, "Unable to retrieve notifications."

    finally:
        if connection:
            connection.close()


def mark_student_notification_read(user_id, notification_id):
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE notifications
            SET is_read = 1
            WHERE notification_id = %s
              AND user_id = %s
        """, (notification_id, user_id))

        updated = cursor.rowcount

        connection.commit()
        cursor.close()

        if updated == 0:
            return False, "Notification not found."

        return True, None

    except Exception as e:
        if connection:
            connection.rollback()

        print("MARK NOTIFICATION READ ERROR:", repr(e))
        return False, "Unable to update notification."

    finally:
        if connection:
            connection.close()


def mark_all_student_notifications_read(user_id):
    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE notifications
            SET is_read = 1
            WHERE user_id = %s
              AND is_read = 0
        """, (user_id,))

        connection.commit()
        cursor.close()

        return True, None

    except Exception as e:
        if connection:
            connection.rollback()

        print("MARK ALL NOTIFICATIONS READ ERROR:", repr(e))
        return False, "Unable to mark notifications as read."

    finally:
        if connection:
            connection.close()



def get_student_notification_by_id(user_id, notification_id):

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                notification_id,
                user_id,
                request_id,
                title,
                message,
                is_read,
                created_at
            FROM notifications
            WHERE notification_id = %s
              AND user_id = %s
            LIMIT 1
        """, (notification_id, user_id))

        notification = cursor.fetchone()

        cursor.close()

        return notification, None

    except Exception as e:
        print("GET NOTIFICATION DETAIL ERROR:", repr(e))
        return None, "Unable to retrieve notification."

    finally:
        if connection:
            connection.close()
