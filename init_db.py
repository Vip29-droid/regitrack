"""Create all tables + starter data on an empty MySQL database.

Safe to run many times: if the `users` table already exists it does nothing
(so your live data is never overwritten).  Use `python init_db.py --force`
only if you really want to re-run the SQL file.
"""
import sys
from pathlib import Path

from db_connection import get_connection

SQL_FILE = Path(__file__).parent / "database_render.sql"


def split_statements(sql):
    """Split SQL text on ';' while respecting quotes and comments."""
    statements, buf = [], []
    quote = None
    i, n = 0, len(sql)
    while i < n:
        c = sql[i]
        if quote:
            buf.append(c)
            if c == "\\" and quote != "`":
                buf.append(sql[i + 1]); i += 1
            elif c == quote:
                if quote != "`" and i + 1 < n and sql[i + 1] == quote:
                    buf.append(sql[i + 1]); i += 1
                else:
                    quote = None
        elif c in ("'", '"', "`"):
            quote = c; buf.append(c)
        elif sql.startswith("--", i) and (i + 2 >= n or sql[i + 2] in " \t\r\n"):
            while i < n and sql[i] != "\n":
                i += 1
            continue
        elif sql.startswith("/*", i) and not sql.startswith("/*!", i):
            i = sql.index("*/", i) + 1
        elif c == ";":
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
        else:
            buf.append(c)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def cleanup(cursor):
    """Remove half-created objects after a failed first-time setup."""
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    cursor.execute("SHOW FULL TABLES")
    for name, kind in cursor.fetchall():
        keyword = "VIEW" if kind == "VIEW" else "TABLE"
        cursor.execute(f"DROP {keyword} IF EXISTS `{name}`")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")


# Small fixes applied on every start so databases that were already set up
# keep working with newer code. Each one is safe to run repeatedly.
MIGRATIONS = [
    # The code never fills this in; strict databases (TiDB) need it optional.
    "ALTER TABLE request_details MODIFY pickup_date DATE NULL DEFAULT NULL",
    # The QR code insert only supplies request_id.
    "ALTER TABLE qr_tokens MODIFY token_hash CHAR(64) NULL DEFAULT NULL",
    "ALTER TABLE qr_tokens MODIFY expires_at DATETIME NULL DEFAULT NULL",
    # Forgot-password feature.
    """CREATE TABLE IF NOT EXISTS password_reset_codes (
        reset_id INT(11) NOT NULL AUTO_INCREMENT,
        user_id INT(11) NOT NULL,
        code_hash VARCHAR(255) NOT NULL,
        expires_at DATETIME NOT NULL,
        attempts TINYINT(3) UNSIGNED NOT NULL DEFAULT 0,
        used_at DATETIME DEFAULT NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (reset_id),
        KEY idx_reset_user (user_id),
        KEY idx_reset_expiry (expires_at),
        CONSTRAINT fk_reset_user FOREIGN KEY (user_id)
            REFERENCES users (user_id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
]

# Updated document requirements (replaces the original 14 rows once).
NEW_REQUIREMENTS = [
    (1, "Valid school ID or government-issued ID", 1),
    (1, "Cleared accountabilities", 1),
    (1, "Request letter (for alumni, if applicable)", 0),
    (1, "Proof of graduation or completion (if applicable)", 0),
    (2, "Valid school ID or government-issued ID", 1),
    (2, "Currently enrolled status", 1),
    (2, "Proof of enrollment or registration form (if applicable)", 0),
    (3, "Valid school ID or government-issued ID", 1),
    (3, "Term or semester to be covered", 1),
    (3, "Cleared accountabilities", 1),
    (4, "Valid school ID or government-issued ID", 1),
    (4, "Clearance from the Student Affairs Office", 1),
    (4, "Cleared accountabilities", 1),
    (5, "Valid school ID or government-issued ID", 1),
    (5, "Cleared accountabilities", 1),
    (5, "Request letter", 1),
    (5, "Proof of graduation (if applicable)", 0),
    (6, "Valid school ID or government-issued ID", 1),
    (6, "Request letter or authorization from receiving school (if applicable)", 0),
    (6, "Receiving school details (if applicable)", 0),
    (6, "Authorization letter if claimed by a representative", 0),
]


def sync_requirements(cursor, connection):
    """Replace the original requirement rows with the updated list, once."""
    try:
        cursor.execute(
            "SELECT COUNT(*) FROM document_requirements "
            "WHERE requirement_text = 'Valid school ID or government-issued ID'"
        )
        if cursor.fetchone()[0] > 0:
            return  # already updated
        cursor.execute("DELETE FROM document_requirements")
        cursor.executemany(
            "INSERT INTO document_requirements "
            "(document_id, requirement_text, is_required) VALUES (%s, %s, %s)",
            NEW_REQUIREMENTS,
        )
        connection.commit()
        print("Document requirements updated.")
    except Exception as error:
        connection.rollback()
        print(f"Requirements update skipped: {error}")


def run_migrations(cursor, connection):
    for statement in MIGRATIONS:
        try:
            cursor.execute(statement)
            connection.commit()
        except Exception as error:
            print(f"Migration skipped: {error}")
    sync_requirements(cursor, connection)


def main():
    force = "--force" in sys.argv
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SHOW TABLES LIKE 'users'")
        if cursor.fetchone() and not force:
            print("Database already initialised - nothing to do.")
            run_migrations(cursor, connection)
            return

        statements = split_statements(SQL_FILE.read_text(encoding="utf-8"))
        print(f"Running {len(statements)} statements...")
        try:
            for stmt in statements:
                up = stmt.upper()
                if up.startswith(("START TRANSACTION", "COMMIT")):
                    continue
                cursor.execute(stmt)
            connection.commit()
            print("Database initialised successfully.")
            run_migrations(cursor, connection)
        except Exception:
            if not force:
                cleanup(cursor)  # leave an empty DB so the next run retries
            raise
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
