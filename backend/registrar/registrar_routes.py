from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
from db_connection import get_connection


from backend.registrar.registrar_service import (
    get_registrar_dashboard,
    get_registrar_requests,
    get_registrar_request_details,
    decide_registrar_request,
    get_registrar_pending_count,
    release_registrar_request,
    get_claim_logs,
    get_request_by_reference,
    redeem_registrar_qr_request,
    start_registrar_review
)


registrar_bp = Blueprint(
    "registrar",
    __name__,
    url_prefix="/registrar"
)


@registrar_bp.route("/dashboard")
@login_required
def registrar_dashboard():
    return render_template("registrar/staff_main.html")


@registrar_bp.route("/api/dashboard", methods=["GET"])
@login_required
def registrar_dashboard_api():

    try:
        user_id = int(current_user.get_id())

        dashboard, error = get_registrar_dashboard(user_id)

        if error:
            return jsonify({
                "success": False,
                "message": error
            }), 403

        return jsonify({
            "success": True,
            **dashboard
        }), 200

    except Exception as error:
        print("Registrar dashboard route error:", error)

        return jsonify({
            "success": False,
            "message": "An error occurred while loading the dashboard."
        }), 500




@registrar_bp.route("/request_page")
@login_required
def registrar_request_page():
    return render_template("registrar/staff_request_page.html")



@registrar_bp.route("/request_list")
@login_required
def registrar_request_list():
    return render_template("registrar/staff_request_list.html")


@registrar_bp.route("/api/requests", methods=["GET"])
@login_required
def registrar_requests_api():

    try:
        user_id = int(current_user.get_id())

        requests, error = get_registrar_requests(user_id)

        if error:
            return jsonify({
                "success": False,
                "message": error
            }), 403

        return jsonify({
            "success": True,
            "requests": requests
        }), 200

    except Exception as error:
        print("Registrar requests route error:", error)

        return jsonify({
            "success": False,
            "message": "An error occurred while loading document requests."
        }), 500




@registrar_bp.route("/scan")
@login_required
def registrar_scan():
    return render_template("registrar/staff_scan.html")



@registrar_bp.route("/api/requests/<int:request_id>", methods=["GET"])
@login_required
def registrar_request_details_api(request_id):

    try:
        user_id = int(current_user.get_id())

        request_data, error = get_registrar_request_details(
            user_id,
            request_id
        )

        if error:
            status_code = 403 if error == "Unauthorized access." else 404

            return jsonify({
                "success": False,
                "message": error
            }), status_code

        return jsonify({
            "success": True,
            "request": request_data
        }), 200

    except Exception as error:
        print("Registrar request detail route error:", error)

        return jsonify({
            "success": False,
            "message": "An error occurred while loading request details."
        }), 500



@registrar_bp.route("/api/requests/<int:request_id>/decision", methods=["POST"])
@login_required
def registrar_request_decision_api(request_id):
    try:
        user_id = int(current_user.get_id())
        data = request.get_json() or {}

        decision = data.get("status")
        remarks = (data.get("remarks") or "").strip()

        if decision not in ["Ready for Pickup", "Rejected"]:
            return jsonify({
                "success": False,
                "message": "Invalid decision."
            }), 400

        if decision == "Rejected" and not remarks:
            return jsonify({
                "success": False,
                "message": "Rejection remarks are required."
            }), 400

        # Map the UI decision to the actual database status
        new_status = (
            "Ready for Pickup" if decision == "Ready for Pickup"
            else "Rejected"
        )

        success, error = decide_registrar_request(
            user_id,
            request_id,
            new_status,
            remarks
        )

        if not success:
            return jsonify({
                "success": False,
                "message": error
            }), 400

        return jsonify({
            "success": True,
            "message": "Request decision updated successfully."
        }), 200

    except Exception as error:
        print("Request decision API error:", error)

        return jsonify({
            "success": False,
            "message": "An error occurred while updating the request."
        }), 500



@registrar_bp.route("/api/requests/pending-count", methods=["GET"])
@login_required
def registrar_pending_count_api():
    try:
        user_id = int(current_user.get_id())

        count, error = get_registrar_pending_count(user_id)

        if error:
            return jsonify({
                "success": False,
                "message": error
            }), 403

        return jsonify({
            "success": True,
            "count": count
        }), 200

    except Exception as error:
        print("Pending count API error:", error)

        return jsonify({
            "success": False,
            "message": "Unable to retrieve pending requests."
        }), 500



@registrar_bp.route(
    "/api/requests/<int:request_id>/release",
    methods=["POST"]
)
@login_required
def registrar_release_request_api(request_id):

    try:
        user_id = int(current_user.get_id())
        data = request.get_json() or {}

        checked_requirements = data.get("checked_requirements", [])
        payment_verified = data.get("payment_verified", False)
        fee_verified = data.get("fee_verified", False)

        if not isinstance(checked_requirements, list):
            return jsonify({
                "success": False,
                "message": "Invalid requirements checklist."
            }), 400

        success, error = release_registrar_request(
            user_id=user_id,
            request_id=request_id,
            checked_requirements=checked_requirements,
            payment_verified=payment_verified,
            fee_verified=fee_verified
        )

        if not success:
            return jsonify({
                "success": False,
                "message": error
            }), 400

        return jsonify({
            "success": True,
            "message": "Document request successfully released."
        }), 200

    except Exception as error:
        print("Registrar release route error:", error)

        return jsonify({
            "success": False,
            "message": "An error occurred while releasing the request."
        }), 500




@registrar_bp.route("/api/claim-logs", methods=["GET"])
@login_required
def registrar_claim_logs():
    logs, error = get_claim_logs()

    if error:
        return jsonify({
            "success": False,
            "message": error
        }), 500

    return jsonify({
        "success": True,
        "logs": logs
    }), 200


# ================= SCAN REQUEST API =================

@registrar_bp.route("/api/scan-request", methods=["POST"])
@login_required
def scan_request_api():

    try:
        data = request.get_json() or {}

        reference_number = str(
            data.get("reference_number", "")
        ).strip().upper()

        if not reference_number:
            return jsonify({
                "success": False,
                "message": "Reference number is required."
            }), 400

        # Verify active Registrar Staff
        user_id = int(current_user.get_id())

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute("""
                SELECT r.role_name
                FROM users u
                INNER JOIN roles r ON u.role_id = r.role_id
                WHERE u.user_id = %s
                  AND u.account_status = 'Active'
                LIMIT 1
            """, (user_id,))

            user = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        if not user or user["role_name"] != "Registrar Staff":
            return jsonify({
                "success": False,
                "message": "Unauthorized access."
            }), 403

        # Retrieve request details
        result = get_request_by_reference(reference_number)

        if not result:
            return jsonify({
                "success": False,
                "message": "No request found with that reference number."
            }), 404

        return jsonify({
            "success": True,
            "request_id": result["request_id"],
            "reference_number": result["reference_number"],
            "student_name": result["student_name"],
            "student_number": result["student_number"],
            "document_name": result["document_name"],
            "status": result["status"]
        }), 200

    except Exception as e:
        print("QR Scan API Error:", e)

        return jsonify({
            "success": False,
            "message": "An error occurred while verifying the request."
        }), 500


# ================= REDEEM QR REQUEST API =================

@registrar_bp.route(
    "/api/requests/<int:request_id>/redeem-qr",
    methods=["POST"]
)
@login_required
def redeem_qr_request_api(request_id):

    try:
        user_id = int(current_user.get_id())

        # Verify active Registrar Staff
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute("""
                SELECT r.role_name
                FROM users u
                INNER JOIN roles r ON u.role_id = r.role_id
                WHERE u.user_id = %s
                  AND u.account_status = 'Active'
                LIMIT 1
            """, (user_id,))

            user = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        if not user or user["role_name"] != "Registrar Staff":
            return jsonify({
                "success": False,
                "message": "Unauthorized access."
            }), 403

        success, message = redeem_registrar_qr_request(
            user_id=user_id,
            request_id=request_id
        )

        if not success:
            return jsonify({
                "success": False,
                "message": message
            }), 400

        return jsonify({
            "success": True,
            "message": message
        }), 200

    except Exception as e:
        print("Redeem QR API Error:", e)

        return jsonify({
            "success": False,
            "message": "Unable to redeem QR code."
        }), 500



@registrar_bp.route(
    "/api/requests/<int:request_id>/start-review",
    methods=["POST"]
)
@login_required
def start_review(request_id):

    user_id = int(current_user.get_id())

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        # Verify active Registrar Staff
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
            return jsonify({
                "success": False,
                "message": "Unauthorized access."
            }), 403

    finally:
        cursor.close()
        connection.close()

    success, message = start_registrar_review(user_id, request_id)

    if not success:
        return jsonify({
            "success": False,
            "message": message
        }), 400

    return jsonify({
        "success": True,
        "message": message
    }), 200