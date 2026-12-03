"""Copy a legacy SQLite database (server/expense_tracker.db) into MongoDB.

Set LEGACY_SQLITE_PATH to use another file. The SQLite file is only read.
"""
import os
import sqlite3
from pathlib import Path

from scripts._mongo_import import copy_tables, print_counts

source_path = Path(os.getenv("LEGACY_SQLITE_PATH", "server/expense_tracker.db"))
if not source_path.is_absolute():
    source_path = Path(__file__).resolve().parents[1] / source_path
if not source_path.is_file():
    raise FileNotFoundError(f"Legacy SQLite database not found: {source_path}")

source = sqlite3.connect(source_path)
source.row_factory = sqlite3.Row


def rows(table):
    exists = source.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone()
    return [dict(row) for row in source.execute(f"SELECT * FROM {table}")] if exists else []


try:
    counts = copy_tables(
        users=rows("users"),
        travelers=rows("travelers"),
        settings=rows("user_settings"),
        expenses=rows("expenses"),
        notifications=rows("notifications"),
    )
finally:
    source.close()

print_counts("SQLite migration", counts)
print("The original SQLite database was left unchanged.")
