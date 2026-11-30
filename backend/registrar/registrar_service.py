import hashlib
import secrets
from backend.email_service import send_request_status_email
from datetime import date, timedelta
from backend.notification_service import notify_student_request_status

from db_connection import get_connection


def get_registrar_dashboard(user_id):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Verify that the logged-in account is Registrar Staff.
        cursor.execute(
            """
            SELECT r.role_name
            FROM users u
            INNER JOIN roles r ON u.role_id = r.role_id
            WHERE u.user_id = %s
              AND u.account_status = 'Active'
            LIMIT 1
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if not user or user["role_name"] != "Registrar Staff":
            return None, "You are not authorized to access the registrar dashboard."

        # ==========================================
        # 1. REQUEST STATISTICS
        # ==========================================

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_requests,

                COALESCE(SUM(status = 'Submitted'), 0)
                    AS pending_requests,

                COALESCE(SUM(status = 'Under Review'), 0)
                    AS under_review_requests,

                COALESCE(SUM(status = 'Processing'), 0)
                    AS processing_requests,

                COALESCE(SUM(status = 'Ready for Pickup'), 0)
                    AS ready_requests,

                COALESCE(SUM(status = 'Released'), 0)
                    AS released_requests,

                COALESCE(SUM(status = 'Rejected'), 0)
                    AS rejected_requests,

                COALESCE(SUM(status = 'Cancelled'), 0)
                    AS cancelled_requests,

                COALESCE(SUM(status = 'On Hold'), 0)
                    AS on_hold_requests

            FROM document_requests
            """
        )

        statistics = cursor.fetchone()

        total = int(statistics["total_requests"] or 0)

        pending = int(statistics["pending_requests"] or 0)
        under_review = int(statistics["under_review_requests"] or 0)
        processing = int(statistics["processing_requests"] or 0)
        ready = int(statistics["ready_requests"] or 0)
        released = int(statistics["released_requests"] or 0)
        rejected = int(statistics["rejected_requests"] or 0)
        cancelled = int(statistics["cancelled_requests"] or 0)
        on_hold = int(statistics["on_hold_requests"] or 0)

        # Requests considered cleared:
        # Ready for Pickup + Released
        cleared = ready + released

        completion_rate = (
            round((cleared / total) * 100)
            if total > 0 else 0
        )

        statistics = {
            "total_requests": total,
            "pending_requests": pending,
            "under_review_requests": under_review,
            "processing_requests": processing,
            "ready_requests": ready,
            "released_requests": released,
            "rejected_requests": rejected,
            "cancelled_requests": cancelled,
            "on_hold_requests": on_hold,
            "cleared_requests": cleared,
            "completion_rate": completion_rate
        }

        # ==========================================
        # 2. RECENT REQUESTS
        # ==========================================

        cursor.execute(
            """
            SELECT
                dr.request_id,
                dr.reference_number,
                dr.status,
                dr.quantity,
                dr.submitted_at,
                s.student_number,
                u.full_name AS student_name,
                d.document_name

            FROM document_requests dr

            INNER JOIN students s
                ON dr.student_id = s.student_id

            INNER JOIN users u
                ON s.user_id = u.user_id

            INNER JOIN documents d
                ON dr.document_id = d.document_id

            ORDER BY
                dr.submitted_at DESC,
                dr.request_id DESC

            LIMIT 6
            """
        )

        recent_requests = cursor.fetchall()

        for request in recent_requests:
            submitted_at = request.get("submitted_at")

            if submitted_at:
                request["submitted_at"] = submitted_at.strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

        # ==========================================
        # 3. WEEKLY THROUGHPUT
        # ==========================================

        today = date.today()

        # Monday of the current week.
        monday = today - timedelta(days=today.weekday())

        sunday = monday + timedelta(days=6)

        # Incoming requests grouped by submission date.
        cursor.execute(
            """
            SELECT
                DATE(submitted_at) AS request_date,
                COUNT(*) AS incoming

            FROM document_requests

            WHERE submitted_at >= %s
              AND submitted_at < %s

            GROUP BY DATE(submitted_at)
            """,
            (
                monday,
                sunday + timedelta(days=1)
            )
        )

        incoming_rows = cursor.fetchall()

        # Approved requests grouped by the date they reached
        # Ready for Pickup or Released.
        cursor.execute(
            """
            SELECT
                DATE(changed_at) AS approval_date,
                COUNT(DISTINCT request_id) AS approved

            FROM request_status_history

            WHERE new_status IN (
                'Ready for Pickup',
                'Released'
            )

              AND changed_at >= %s
              AND changed_at < %s

            GROUP BY DATE(changed_at)
            """,
            (
                monday,
                sunday + timedelta(days=1)
            )
        )

        approved_rows = cursor.fetchall()

        incoming_map = {
            row["request_date"]: int(row["incoming"])
            for row in incoming_rows
        }

        approved_map = {
            row["approval_date"]: int(row["approved"])
            for row in approved_rows
        }

        weekly_throughput = []

        for day_offset in range(7):
            current_day = monday + timedelta(days=day_offset)

            weekly_throughput.append({
                "date": current_day.isoformat(),
                "day": current_day.strftime("%a"),
                "incoming": incoming_map.get(current_day, 0),
                "approved": approved_map.get(current_day, 0)
            })

        # ==========================================
        # 4. AVERAGE TURNAROUND TIME
        # ==========================================

        cursor.execute(
            """
            SELECT
                AVG(
                    TIMESTAMPDIFF(
                        MINUTE,
                        submitted_at,
                        ready_at
                    )
                ) AS average_minutes

            FROM document_requests

            WHERE ready_at IS NOT NULL
            """
        )

        turnaround = cursor.fetchone()

        average_minutes = turnaround["average_minutes"]

        if average_minutes is not None:
            average_minutes = round(float(average_minutes), 1)

            if average_minutes >= 60:
                average_turnaround = (
                    f"{average_minutes / 60:.1f} hrs"
                )
            else:
                average_turnaround = f"{average_minutes:.0f} mins"
        else:
            average_turnaround = "No data"

        return {
            "statistics": statistics,
            "recent_requests": recent_requests,
            "weekly_throughput": weekly_throughput,
            "average_turnaround": average_turnaround
        }, None

    except Exception as error:
        print("Registrar dashboard service error:", error)

        return None, "Unable to retrieve dashboard information."

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()



def get_registrar_requests(user_id):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # ==========================================
        # 1. VERIFY REGISTRAR STAFF ACCOUNT
        # ==========================================

        cursor.execute(
            """
            SELECT r.role_name
            FROM users u
            INNER JOIN roles r ON u.role_id = r.role_id
            WHERE u.user_id = %s
              AND u.account_status = 'Active'
            LIMIT 1
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if not user or user["role_name"] != "Registrar Staff":
            return None, "You are not authorized to access registrar requests."

        # ==========================================
        # 2. FETCH ALL DOCUMENT REQUESTS
        # ==========================================

        cursor.execute(
            """
            SELECT
                dr.request_id,
                dr.reference_number,
                dr.status,
                dr.quantity,
                dr.submitted_at,

                s.student_number,
                u.full_name AS student_name,

                d.document_name,
                dr.total_fee

            FROM document_requests dr

            INNER JOIN students s
                ON dr.student_id = s.student_id

            INNER JOIN users u
                ON s.user_id = u.user_id

            INNER JOIN documents d
                ON dr.document_id = d.document_id

            ORDER BY
                dr.submitted_at DESC,
                dr.request_id DESC
            """
        )

        requests = cursor.fetchall()

        # ==========================================
        # 3. FORMAT DATA FOR JSON
        # ==========================================

        for request in requests:

            submitted_at = request.get("submitted_at")

            if submitted_at:
                request["submitted_at"] = submitted_at.strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

        return requests, None

    except Exception as error:
        print("Registrar request list service error:", error)

        return None, "Unable to retrieve document requests."

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()



def get_registrar_request_details(user_id, request_id):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # ==========================================
        # 1. VERIFY REGISTRAR STAFF
        # ==========================================

        cursor.execute(
            """
            SELECT r.role_name
            FROM users u
            INNER JOIN roles r
                ON u.role_id = r.role_id
            WHERE u.user_id = %s
              AND u.account_status = 'Active'
            LIMIT 1
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if not user or user["role_name"] != "Registrar Staff":
            return None, "Unauthorized access."

        # ==========================================
        # 2. FETCH SELECTED REQUEST
        # ==========================================

        cursor.execute(
            """
            SELECT
                dr.request_id,
                dr.reference_number,
                dr.status,
                dr.quantity,
                dr.purpose,
                dr.submitted_at,
                dr.released_at,
                dr.ready_at,
                dr.remarks,
                dr.document_id,
                dr.total_fee,
                

                s.student_number,
                u.full_name AS student_name,
                u.email AS student_email,

                d.document_name,
                

                CASE
                    WHEN dr.status = 'Ready for Pickup' THEN qr.used_at
                    ELSE NULL
                END AS used_at

            FROM document_requests dr

            INNER JOIN students s
                ON dr.student_id = s.student_id

            INNER JOIN users u
                ON s.user_id = u.user_id

            INNER JOIN documents d
                ON dr.document_id = d.document_id
            
            LEFT JOIN qr_tokens qr
                ON qr.request_id = dr.request_id

            WHERE dr.request_id = %s
            LIMIT 1
            """,
            (request_id,)
        )

        request = cursor.fetchone()

        if not request:
            return None, "Request not found."

        # ==========================================
        # 3. FORMAT DATA
        # ==========================================

        if request.get("submitted_at"):
            request["submitted_at"] = request["submitted_at"].strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        if request.get("released_at"):
            request["released_at"] = request["released_at"].strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        if request.get("ready_at"):
            request["ready_at"] = request["ready_at"].strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )

        if request.get("used_at"):
                    request["used_at"] = request["used_at"].strftime(
                                "%Y-%m-%d %H:%M:%S"
                            )
        


        # ==========================================
        # 4. FETCH DOCUMENT REQUIREMENTS
        # ==========================================

        cursor.execute("""
            SELECT
                requirement_id,
                requirement_text,
                is_required
            FROM document_requirements
            WHERE document_id = %s
            ORDER BY requirement_id ASC
        """, (request["document_id"],))

        requirements = cursor.fetchall()

        request["requirements"] = requirements
        
        # ==========================================
        # 4. FETCH REQUEST STATUS HISTORY
        # ==========================================

        cursor.execute(
            """
            SELECT
                new_status,
                changed_at

            FROM request_status_history

            WHERE request_id = %s

            ORDER BY changed_at ASC
            """,
            (request_id,)
        )

        history = cursor.fetchall()

        for item in history:
            if item.get("changed_at"):
                item["changed_at"] = item["changed_at"].strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

        request["timeline"] = history

        return request, None

    except Exception as error:
        print("Registrar request detail service error:", error)

        return None, "Unable to retrieve request details."

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


def decide_registrar_request(user_id, request_id, new_status, remarks):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # 1. Verify Registrar Staff
        cursor.execute("""
            SELECT r.role_name
            FROM users u
            INNER JOIN roles r ON u.role_id = r.role_id
            WHERE u.user_id = %s
              AND u.account_status = 'Active'
            LIMIT 1
        """, (user_id,))

        user = cursor.fetchone()

        if not user or user["role_name"] != "Registrar Staff":
            return False, "Unauthorized access."

        # 2. Check request
        cursor.execute("""
            SELECT request_id, status
            FROM document_requests
            WHERE request_id = %s
            LIMIT 1
        """, (request_id,))

        req = cursor.fetchone()

        if not req:
            return False, "Request not found."

        if req["status"] not in ["Submitted", "Processing"]:
            return False, "This request can no longer be approved or rejected."

        # 3. Update request status, remarks, and ready_at
        cursor.execute("""
            UPDATE document_requests
            SET
                status = %s,
                remarks = %s,
                ready_at = CASE
                    WHEN %s = 'Ready for Pickup' THEN NOW()
                    ELSE ready_at
                END
            WHERE request_id = %s
        """, (
            new_status,
            remarks,
            new_status,
            request_id
        ))

        # 4. Record status history
        cursor.execute("""
            INSERT INTO request_status_history
                (request_id, previous_status, new_status, changed_by, remarks, changed_at)
            VALUES (%s, %s, %s, %s, %s, NOW())
        """, (
            request_id,
            req["status"],
            new_status,
            user_id,
            remarks
        ))

        # 4. Generate QR token when approved (Ready for Pickup)
        if new_status == "Ready for Pickup":
            # token_hash and expires_at are required (NOT NULL) columns.
            # Strict databases such as TiDB reject the insert without them.
            token_hash = hashlib.sha256(
                secrets.token_urlsafe(32).encode("utf-8")
            ).hexdigest()

            cursor.execute("""
                INSERT INTO qr_tokens (request_id, token_hash, expires_at)
                VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL 7 DAY))
            """, (request_id, token_hash))

        connection.commit()
        notify_student_request_status(
                    request_id,
                    new_status,
                    remarks
                )
        return True, None

    except Exception as error:
        if connection:
            connection.rollback()

        print("Decision service error:", error)
        return False, "Unable to update request."

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()




def get_registrar_pending_count(user_id):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Verify Registrar Staff
        cursor.execute("""
            SELECT r.role_name
            FROM users u
            INNER JOIN roles r ON u.role_id = r.role_id
            WHERE u.user_id = %s
              AND u.account_status = 'Active'
            LIMIT 1
        """, (user_id,))

        user = cursor.fetchone()

        if not user or user["role_name"] != "Registrar Staff":
            return None, "Unauthorized access."

        # Count requests needing action
        cursor.execute("""
            SELECT COUNT(*) AS pending_count
            FROM document_requests
            WHERE status IN ('Submitted', 'Processing')
        """)

        result = cursor.fetchone()

        return result["pending_count"], None

    except Exception as error:
        print("Pending count service error:", error)
        return None, "Unable to retrieve pending requests."

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()




def release_registrar_request(user_id, request_id, checked_requirements,
                             payment_verified, fee_verified):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # ==========================================
        # 1. VERIFY REGISTRAR STAFF
        # ==========================================

        cursor.execute("""
            SELECT u.user_id, u.email, r.role_name
            FROM users u
            INNER JOIN roles r ON u.role_id = r.role_id
            WHERE u.user_id = %s
              AND u.account_status = 'Active'
            LIMIT 1
        """, (user_id,))

        user = cursor.fetchone()

        if not user or user["role_name"] != "Registrar Staff":
            return False, "Unauthorized access."

        # ==========================================
        # 2. LOCK AND CHECK REQUEST
        # ==========================================

        cursor.execute("""
            SELECT request_id, document_id, status, reference_number
            FROM document_requests
            WHERE request_id = %s
            LIMIT 1
            FOR UPDATE
        """, (request_id,))

        req = cursor.fetchone()

        if not req:
            return False, "Request not found."

        if req["status"] != "Ready for Pickup":
            return False, "This request is not ready for release."


        # ==========================================
        # 4. VERIFY REQUIREMENTS CHECKLIST
        # ==========================================

        cursor.execute("""
            SELECT requirement_id
            FROM document_requirements
            WHERE document_id = %s
              AND is_required = 1
        """, (req["document_id"],))

        required_requirements = {
            item["requirement_id"] for item in cursor.fetchall()
        }

        checked_requirements = set(checked_requirements or [])

        if not required_requirements.issubset(checked_requirements):
            return False, "Not all required documents have been verified."

        # ==========================================
        # 5. VERIFY PAYMENT CHECKLIST
        # ==========================================

        if not payment_verified or not fee_verified:
            return False, "Payment verification is incomplete."

        # ==========================================
        # 6. UPDATE DOCUMENT REQUEST
        # ==========================================

        cursor.execute("""
            UPDATE document_requests
            SET status = 'Released',
                released_at = NOW()
            WHERE request_id = %s
        """, (request_id,))

        # ==========================================
        # 8. RECORD STATUS HISTORY
        # ==========================================

        cursor.execute("""
            INSERT INTO request_status_history
                (request_id, previous_status, new_status,
                 changed_by, remarks, changed_at)
            VALUES (%s, %s, %s, %s, %s, NOW())
        """, (
            request_id,
            req["status"],
            "Released",
            user_id,
            "Requirements and payment verified. Document released."
        ))

        # ==========================================
        # 9. RECORD AUDIT LOG
        # ==========================================

        cursor.execute("""
            INSERT INTO audit_logs
                (user_id, actor_email, action, details, created_at)
            VALUES (%s, %s, %s, %s, NOW())
        """, (
            user_id,
            user["email"],
            "Document Request Released",
            f"Released document request {req['reference_number']} "
            f"(Request ID: {request_id}) after requirements and payment verification."
        ))

        # ==========================================
        # 10. COMMIT
        # ==========================================

        connection.commit()
        notify_student_request_status(request_id, "Released")
        return True, None

    except Exception as error:
        if connection:
            connection.rollback()

        print("Release service error:", error)
        return False, "Unable to release document request."

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()




def get_claim_logs():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                qr.used_at,
                dr.reference_number,
                u.full_name AS student_name,
                d.document_name
            FROM qr_tokens qr
            INNER JOIN document_requests dr
                ON qr.request_id = dr.request_id
            INNER JOIN students s
                ON dr.student_id = s.student_id
            INNER JOIN users u
                ON s.user_id = u.user_id
            INNER JOIN documents d
                ON dr.document_id = d.document_id
            WHERE qr.used_at IS NOT NULL
            ORDER BY qr.used_at DESC
        """)

        return cursor.fetchall(), None

    except Exception:
        return None, "Unable to retrieve claim logs."

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ================= SCAN REQUEST =================

def get_request_by_reference(reference_number):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                dr.request_id,
                dr.reference_number,
                dr.status,
                s.student_number,
                u.full_name AS student_name,
                d.document_name

            FROM document_requests dr

            INNER JOIN students s
                ON dr.student_id = s.student_id

            INNER JOIN users u
                ON s.user_id = u.user_id

            INNER JOIN documents d
                ON dr.document_id = d.document_id

            WHERE dr.reference_number = %s
            LIMIT 1
        """, (reference_number,))

        request_data = cursor.fetchone()

        if not request_data:
            return None

        return request_data

    except Exception as e:
        print("Get Request By Reference Error:", e)
        raise

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()



# ================= REDEEM QR REQUEST =================

def redeem_registrar_qr_request(user_id, request_id):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        connection.start_transaction()

        # Check request status and lock the request
        cursor.execute("""
            SELECT request_id, status
            FROM document_requests
            WHERE request_id = %s
            FOR UPDATE
        """, (request_id,))

        request_data = cursor.fetchone()

        if not request_data:
            connection.rollback()
            return False, "Request not found."

        if request_data["status"] != "Ready for Pickup":
            connection.rollback()
            return False, "Only requests that are Ready for Pickup can be redeemed."

        # Retrieve and lock the QR token
        cursor.execute("""
            SELECT qr_token_id, used_at
            FROM qr_tokens
            WHERE request_id = %s
            ORDER BY qr_token_id DESC
            LIMIT 1
            FOR UPDATE
        """, (request_id,))

        qr_data = cursor.fetchone()

        if not qr_data:
            connection.rollback()
            return False, "No QR token found for this request."

        if qr_data["used_at"] is not None:
            connection.rollback()
            return False, "This QR code has already been redeemed."

        # Mark QR token as used
        cursor.execute("""
            UPDATE qr_tokens
            SET used_at = NOW()
            WHERE qr_token_id = %s
              AND used_at IS NULL
        """, (qr_data["qr_token_id"],))

        if cursor.rowcount != 1:
            connection.rollback()
            return False, "This QR code has already been redeemed."

        connection.commit()

        return True, "QR code successfully redeemed."

    except Exception as e:
        if connection:
            connection.rollback()

        print("Redeem QR Request Error:", e)
        return False, "An error occurred while redeeming the QR code."

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


def start_registrar_review(user_id, request_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        # Verify that the request exists and lock it
        cursor.execute("""
            SELECT request_id, status
            FROM document_requests
            WHERE request_id = %s
            FOR UPDATE
        """, (request_id,))

        request = cursor.fetchone()

        if not request:
            connection.rollback()
            return False, "Request not found."

        # Only change Submitted requests
        if request["status"] != "Submitted":
            connection.rollback()

            if request["status"] == "Processing":
                return True, "Request is already being processed."

            return True, "No status change is needed."

        # Update request status
        cursor.execute("""
            UPDATE document_requests
            SET status = 'Processing'
            WHERE request_id = %s
              AND status = 'Submitted'
        """, (request_id,))

        # Record status history
        cursor.execute("""
            INSERT INTO request_status_history (
                request_id,
                previous_status,
                new_status,
                changed_by,
                remarks,
                changed_at
            )
            VALUES (%s, %s, %s, %s, %s, NOW())
        """, (
            request_id,
            "Submitted",
            "Processing",
            user_id,
            "Registrar opened the request for review."
        ))

        connection.commit()
        notify_student_request_status(request_id, "Processing")
        return True, "Request is now being processed."

    except Exception as e:
        connection.rollback()
        print("Start review error:", e)
        return False, "Unable to update request status."

    finally:
        cursor.close()
        connection.close()


