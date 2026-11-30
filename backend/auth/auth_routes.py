import secrets
import hashlib
import hmac

from flask import Blueprint, request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user
from db_connection import get_connection

from backend.auth.auth_service import authenticate_user
from backend.auth.permissions import is_valid_role

from backend.auth.register_service import register_student
from backend.email_service import send_password_reset_code, send_password_changed_email
from backend.auth.password_handler import hash_password


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "success": False,
            "message": "JSON request body is required."
        }), 400

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "success": False,
            "message": "Email and password are required."
        }), 400

    user = authenticate_user(email, password)

    if not user:
        return jsonify({
            "success": False,
            "message": "Invalid email or password, or account inactive."
        }), 401

    if not is_valid_role(user.role):
        return jsonify({
            "success": False,
            "message": "Account role is not recognized."
        }), 403

    # Prevent session reuse after login
    logout_user()

    login_user(user)

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "user": {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role
        }
    }), 200


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    return jsonify({
        "success": True,
        "message": "Logout successful."
    }), 200


@auth_bp.route("/me", methods=["GET"])
@login_required
def current_session():

    return jsonify({
        "success": True,
        "user": {
            "user_id": current_user.user_id,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "role": current_user.role
        }
    }), 200


# =========================================
# STUDENT REGISTRATION API
# =========================================

@auth_bp.route("/api/register", methods=["POST"])
def register_api():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "success": False,
            "message": "Invalid request data."
        }), 400

    full_name = data.get("full_name", "")
    student_number = data.get("student_id", "")
    program = data.get("program", "")
    year_level = data.get("year_level", "")
    email = data.get("email", "")
    password = data.get("password", "")

    account, error = register_student(
        full_name=full_name,
        student_number=student_number,
        program=program,
        year_level=year_level,
        email=email,
        password=password
    )

    if error:
        return jsonify({
            "success": False,
            "message": error
        }), 400

    return jsonify({
        "success": True,
        "message": "Account created successfully. You may now log in.",
        "account": {
            "full_name": account["full_name"],
            "email": account["email"]
        }
    }), 201

# ==========================================
# FORGOT PASSWORD - SEND RESET CODE
# ==========================================

@auth_bp.route("/forgot-password", methods=["POST"])
def forgot_password():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()

    if not email:
        return jsonify({
            "success": False,
            "message": "Please enter your email address."
        }), 400

    # Generic response to prevent account enumeration.
    generic_response = {
        "success": True,
        "message": (
            "If an active student account exists with that email, "
            "a verification code will be sent."
        )
    }

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # FIND ACTIVE STUDENT ACCOUNT
        cursor.execute("""
            SELECT
                u.user_id,
                u.email,
                u.full_name
            FROM users u
            JOIN roles r ON r.role_id = u.role_id
            WHERE LOWER(u.email) = %s
              AND u.account_status = 'Active'
            LIMIT 1
        """, (email,))

        user = cursor.fetchone()

        if not user:
            return jsonify(generic_response), 200

        user_id = user["user_id"]

        # RATE LIMIT: MAXIMUM 3 CODES PER 15 MINUTES
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM password_reset_codes
            WHERE user_id = %s
              AND created_at >= DATE_SUB(NOW(), INTERVAL 15 MINUTE)
        """, (user_id,))

        count = cursor.fetchone()["total"]

        if count >= 3:
            return jsonify(generic_response), 200

        # GENERATE SECURE 6-DIGIT OTP
        code = str(secrets.randbelow(900000) + 100000)

        # HASH OTP USING SECRET KEY
        secret = current_app.config["SECRET_KEY"]

        code_hash = hmac.new(
            secret.encode("utf-8"),
            f"{user_id}:{code}".encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        # INVALIDATE PREVIOUS UNUSED CODES
        cursor.execute("""
            UPDATE password_reset_codes
            SET used_at = NOW()
            WHERE user_id = %s
              AND used_at IS NULL
        """, (user_id,))

        # SAVE NEW OTP HASH
        cursor.execute("""
            INSERT INTO password_reset_codes (
                user_id,
                code_hash,
                expires_at
            )
            VALUES (
                %s,
                %s,
                DATE_ADD(NOW(), INTERVAL 10 MINUTE)
            )
        """, (
            user_id,
            code_hash
        ))

        connection.commit()

        # SEND OTP THROUGH EMAIL SERVICE
        email_sent = send_password_reset_code(
            recipient=user["email"],
            student_name=user["full_name"] or "Student",
            verification_code=code,
            expires_minutes=10
        )

        # HANDLE EMAIL FAILURE
        if not email_sent:

            cursor.execute("""
                UPDATE password_reset_codes
                SET used_at = NOW()
                WHERE user_id = %s
                  AND code_hash = %s
                  AND used_at IS NULL
            """, (
                user_id,
                code_hash
            ))

            connection.commit()

            current_app.logger.error(
                "Unable to send password reset code to user ID %s.",
                user_id
            )

            return jsonify({
                "success": False,
                "message": (
                    "Unable to send the verification code. "
                    "Please try again later."
                )
            }), 500

        return jsonify(generic_response), 200

    except Exception:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Forgot password request failed."
        )

        return jsonify({
            "success": False,
            "message": (
                "Unable to process your request right now. "
                "Please try again later."
            )
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

# ==========================================
# RESET PASSWORD - VERIFY CODE AND UPDATE
# ==========================================

@auth_bp.route("/reset-password", methods=["POST"])
def reset_password():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    code = str(data.get("code", "")).strip()
    new_password = str(data.get("new_password", ""))

    if not email or not code or not new_password:
        return jsonify({
            "success": False,
            "message": "Please complete all required fields."
        }), 400

    if not code.isdigit() or len(code) != 6:
        return jsonify({
            "success": False,
            "message": "Invalid verification code."
        }), 400

    if len(new_password) < 6:
        return jsonify({
            "success": False,
            "message": "Password must be at least 6 characters."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # FIND AND LOCK THE ACTIVE STUDENT ACCOUNT
        cursor.execute("""
            SELECT
                u.user_id,
                u.email,
                u.full_name
            FROM users u
            JOIN roles r ON r.role_id = u.role_id
            WHERE LOWER(u.email) = %s
              AND u.account_status = 'Active'
            LIMIT 1
            FOR UPDATE
        """, (email,))

        user = cursor.fetchone()

        if not user:
            connection.rollback()

            return jsonify({
                "success": False,
                "message": "Invalid or expired verification code."
            }), 400

        user_id = user["user_id"]

        # GET THE LATEST UNUSED RESET CODE
        cursor.execute("""
            SELECT
                reset_id,
                code_hash,
                attempts,
                (expires_at <= NOW()) AS is_expired
            FROM password_reset_codes
            WHERE user_id = %s
              AND used_at IS NULL
            ORDER BY created_at DESC
            LIMIT 1
            FOR UPDATE
        """, (user_id,))

        reset_record = cursor.fetchone()

        if not reset_record:
            connection.rollback()

            return jsonify({
                "success": False,
                "message": "Invalid or expired verification code."
            }), 400

        reset_id = reset_record["reset_id"]

        # CHECK EXPIRATION
        if reset_record["is_expired"]:

            cursor.execute("""
                UPDATE password_reset_codes
                SET used_at = NOW()
                WHERE reset_id = %s
            """, (reset_id,))

            connection.commit()

            return jsonify({
                "success": False,
                "message": "Your verification code has expired. Please request a new one."
            }), 400

        # CHECK MAXIMUM ATTEMPTS
        if reset_record["attempts"] >= 5:

            cursor.execute("""
                UPDATE password_reset_codes
                SET used_at = NOW()
                WHERE reset_id = %s
            """, (reset_id,))

            connection.commit()

            return jsonify({
                "success": False,
                "message": "Too many incorrect attempts. Please request a new code."
            }), 429

        # HASH THE SUBMITTED OTP
        secret = current_app.config["SECRET_KEY"]

        submitted_hash = hmac.new(
            secret.encode("utf-8"),
            f"{user_id}:{code}".encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        # VERIFY OTP
        if not hmac.compare_digest(
            submitted_hash,
            reset_record["code_hash"]
        ):

            new_attempts = reset_record["attempts"] + 1

            # Invalidate the code immediately after the fifth wrong attempt.
            cursor.execute("""
                UPDATE password_reset_codes
                SET
                    attempts = %s,
                    used_at = CASE
                        WHEN %s >= 5 THEN NOW()
                        ELSE used_at
                    END
                WHERE reset_id = %s
            """, (new_attempts, new_attempts, reset_id))

            connection.commit()

            if new_attempts >= 5:
                return jsonify({
                    "success": False,
                    "message": "Too many incorrect attempts. Please request a new code."
                }), 429

            return jsonify({
                "success": False,
                "message": "Incorrect verification code."
            }), 400

        # HASH PASSWORD USING THE SAME METHOD AS REGISTRATION
        new_password_hash = hash_password(new_password)

        # UPDATE STUDENT PASSWORD
        cursor.execute("""
            UPDATE users
            SET password_hash = %s
            WHERE user_id = %s
        """, (new_password_hash, user_id))

        # INVALIDATE ALL UNUSED RESET CODES FOR THIS STUDENT
        cursor.execute("""
            UPDATE password_reset_codes
            SET used_at = NOW()
            WHERE user_id = %s
              AND used_at IS NULL
        """, (user_id,))

        # RECORD SUCCESSFUL PASSWORD RESET IN AUDIT LOGS
        cursor.execute("""
            INSERT INTO audit_logs (
                user_id,
                actor_email,
                action,
                details
            )
            VALUES (%s, %s, %s, %s)
        """, (
            user_id,
            user["email"],
            "Student password reset",
            f"User {user['full_name']} successfully reset their password using email verification."
        ))

        # SAVE THE PASSWORD CHANGE
        connection.commit()

        # SEND PASSWORD CHANGE CONFIRMATION EMAIL
        try:
            email_sent = send_password_changed_email(
                recipient=user["email"],
                student_name=user["full_name"] or "Student"
            )

            if not email_sent:
                current_app.logger.warning(
                    "Password changed, but confirmation email could not be sent to user ID %s.",
                    user_id
                )

        except Exception:
            current_app.logger.exception(
                "Password changed, but confirmation email failed for user ID %s.",
                user_id
            )

        return jsonify({
            "success": True,
            "message": "Your password has been successfully updated."
        }), 200

    except Exception:

        if connection:
            connection.rollback()

        current_app.logger.exception(
            "Password reset failed."
        )

        return jsonify({
            "success": False,
            "message": "Unable to reset your password right now."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()
