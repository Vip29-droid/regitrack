import mysql.connector
from mysql.connector import Error

from config import Config


def get_connection():
    """Open a MySQL connection (works locally and on cloud MySQL hosts)."""
    options = dict(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        connection_timeout=15,
    )

    # Cloud MySQL providers (Aiven, TiDB Cloud, etc.) require SSL.
    if Config.DB_SSL:
        options["ssl_disabled"] = False
        options["ssl_verify_cert"] = False

    try:
        connection = mysql.connector.connect(**options)

        if connection.is_connected():
            return connection

    except Error as error:
        print(f"Database connection error: {error}")
        raise

    return None


def test_connection():
    connection = None

    try:
        connection = get_connection()

        if connection and connection.is_connected():
            print("Database connected successfully!")
            return True

    except Error as error:
        print(f"Database connection failed: {error}")
        return False

    finally:
        if connection and connection.is_connected():
            connection.close()
