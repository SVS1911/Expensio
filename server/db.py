"""MongoDB access for Expensio.

Collections (all ids are string UUIDs stored in ``_id``):

* ``users``          - name, email (lowercase, unique), password_hash, profile_image,
                       email_notifications, created_at
* ``expenses``       - user_id, title, amount_cents, category, expense_date (YYYY-MM-DD),
                       description, expense_type, people, people_lower, created_at
* ``travelers``      - user_id, name, name_lower, email, image_data, created_at
* ``user_settings``  - _id = user_id, expense_limit_cents, travel_limit_cents
* ``notifications``  - user_id, kind, title, message, email_status, is_read, created_at

Money is stored as integer cents so totals and limit checks are exact.
"""
import os
from decimal import Decimal, ROUND_HALF_UP

from dotenv import load_dotenv
from pymongo import ASCENDING, DESCENDING, MongoClient

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "expensio").strip() or "expensio"

_client = None


def set_client(client):
    """Inject a client (used by tests and scripts)."""
    global _client
    _client = client


def get_client():
    global _client
    if _client is None:
        if not MONGODB_URI:
            raise RuntimeError("MONGODB_URI must be set to connect to MongoDB.")
        _client = MongoClient(
            MONGODB_URI,
            tz_aware=True,
            serverSelectionTimeoutMS=5000,
            uuidRepresentation="standard",
        )
    return _client


def get_db():
    return get_client()[MONGODB_DATABASE]


def ensure_indexes():
    """Create the indexes the app relies on. Safe to run on every startup."""
    db = get_db()
    db.users.create_index([("email", ASCENDING)], unique=True, name="users_email_unique")
    db.expenses.create_index(
        [("user_id", ASCENDING), ("expense_date", DESCENDING), ("created_at", DESCENDING)],
        name="expenses_user_date_idx",
    )
    db.expenses.create_index(
        [("user_id", ASCENDING), ("expense_type", ASCENDING)],
        name="expenses_user_type_idx",
    )
    db.travelers.create_index(
        [("user_id", ASCENDING), ("name_lower", ASCENDING)],
        unique=True,
        name="travelers_user_name_unique",
    )
    db.notifications.create_index(
        [("user_id", ASCENDING), ("created_at", DESCENDING)],
        name="notifications_user_date_idx",
    )


def amount_in_cents(value):
    return int((Decimal(str(value)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def cents_to_amount(cents):
    return cents / 100


def total_cents(db, user_id, expense_type, exclude_id=None):
    """Sum of a user's expense amounts (in cents) of one type."""
    match = {"user_id": str(user_id), "expense_type": expense_type}
    if exclude_id is not None:
        match["_id"] = {"$ne": str(exclude_id)}
    result = list(db.expenses.aggregate([
        {"$match": match},
        {"$group": {"_id": None, "total": {"$sum": "$amount_cents"}}},
    ]))
    return int(result[0]["total"]) if result else 0
