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
    "ALTER TABLE request_details MODIFY pickup_date DATE NULL DEFAULT NULL",
]


def run_migrations(cursor, connection):
    for statement in MIGRATIONS:
        try:
            cursor.execute(statement)
            connection.commit()
        except Exception as error:
            print(f"Migration skipped: {error}")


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
