"""Copy an existing Expensio SQL Server database into MongoDB.

Requires pyodbc (``pip install pyodbc``) and the old SQLSERVER_CONNECTION_STRING in the
environment/.env. The SQL Server data is only read, never changed. Documents already in
MongoDB (same id or email) are skipped.
"""
import os

from dotenv import load_dotenv

from scripts._mongo_import import copy_tables, print_counts

load_dotenv()
try:
    import pyodbc
except ImportError:
    raise SystemExit("Install pyodbc first: python -m pip install pyodbc")

connection_string = os.getenv("SQLSERVER_CONNECTION_STRING", "").strip()
if not connection_string:
    raise SystemExit("Set SQLSERVER_CONNECTION_STRING to the old SQL Server database.")


def rows(cursor, sql):
    cursor.execute(sql)
    columns = [column[0] for column in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


connection = pyodbc.connect(connection_string, timeout=10)
try:
    cursor = connection.cursor()
    counts = copy_tables(
        users=rows(cursor, "SELECT id, name, email, password_hash, profile_image, email_notifications, created_at FROM users"),
        travelers=rows(cursor, "SELECT id, user_id, name, email, image_data, created_at FROM travelers"),
        settings=rows(cursor, "SELECT user_id, expense_limit, travel_limit FROM user_settings"),
        expenses=rows(cursor, "SELECT id, user_id, title, amount, category, expense_date, description, expense_type, people, created_at FROM expenses"),
        notifications=rows(cursor, "SELECT id, user_id, kind, title, message, email_status, is_read, created_at FROM notifications"),
    )
finally:
    connection.close()

print_counts("SQL Server migration", counts)
print("The SQL Server database was left unchanged.")
