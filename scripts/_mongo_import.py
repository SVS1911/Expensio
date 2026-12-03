"""Shared helpers for the migration scripts."""
from datetime import date, datetime, timezone

from server.db import amount_in_cents, ensure_indexes, get_db


def as_iso_date(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)[:10]


def as_utc(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc)


def copy_tables(users, travelers, settings, expenses, notifications):
    """Insert rows (dicts using the old SQL column names), skipping ids/keys already present.

    Returns a dict of newly inserted counts. Existing documents are never modified.
    """
    ensure_indexes()
    db = get_db()
    counts = {"users": 0, "travelers": 0, "user_settings": 0, "expenses": 0, "notifications": 0}
    user_ids = {}

    for row in users:
        old_id = str(row["id"])
        email = str(row["email"]).strip().lower()
        existing = db.users.find_one({"$or": [{"_id": old_id}, {"email": email}]}, {"_id": 1})
        if existing:
            user_ids[old_id] = existing["_id"]
            continue
        db.users.insert_one({
            "_id": old_id,
            "name": row["name"],
            "email": email,
            "password_hash": row["password_hash"],
            "profile_image": row.get("profile_image"),
            "email_notifications": bool(row.get("email_notifications", True)),
            "created_at": as_utc(row.get("created_at")),
        })
        user_ids[old_id] = old_id
        counts["users"] += 1

    for row in travelers:
        user_id = user_ids.get(str(row["user_id"]))
        if user_id is None:
            continue
        name = str(row["name"]).strip()
        if db.travelers.find_one({"$or": [{"_id": str(row["id"])}, {"user_id": user_id, "name_lower": name.lower()}]}, {"_id": 1}):
            continue
        db.travelers.insert_one({
            "_id": str(row["id"]),
            "user_id": user_id,
            "name": name,
            "name_lower": name.lower(),
            "email": row.get("email") or "",
            "image_data": row.get("image_data"),
            "created_at": as_utc(row.get("created_at")),
        })
        counts["travelers"] += 1

    for row in settings:
        user_id = user_ids.get(str(row["user_id"]))
        if user_id is None or db.user_settings.find_one({"_id": user_id}, {"_id": 1}):
            continue
        limit = lambda value: amount_in_cents(value) if value is not None else None
        db.user_settings.insert_one({
            "_id": user_id,
            "expense_limit_cents": limit(row.get("expense_limit")),
            "travel_limit_cents": limit(row.get("travel_limit")),
        })
        counts["user_settings"] += 1

    for row in expenses:
        user_id = user_ids.get(str(row["user_id"]))
        if user_id is None or db.expenses.find_one({"_id": str(row["id"])}, {"_id": 1}):
            continue
        people = row.get("people") or None
        db.expenses.insert_one({
            "_id": str(row["id"]),
            "user_id": user_id,
            "title": row["title"],
            "amount_cents": amount_in_cents(row["amount"]),
            "category": row["category"],
            "expense_date": as_iso_date(row["expense_date"]),
            "description": row.get("description") or "",
            "expense_type": row.get("expense_type") or "regular",
            "people": people,
            "people_lower": people.lower() if people else None,
            "created_at": as_utc(row.get("created_at")),
        })
        counts["expenses"] += 1

    for row in notifications:
        user_id = user_ids.get(str(row["user_id"]))
        if user_id is None or db.notifications.find_one({"_id": str(row["id"])}, {"_id": 1}):
            continue
        db.notifications.insert_one({
            "_id": str(row["id"]),
            "user_id": user_id,
            "kind": row["kind"],
            "title": row["title"],
            "message": row["message"],
            "email_status": row.get("email_status") or "not_sent",
            "is_read": bool(row.get("is_read")),
            "created_at": as_utc(row.get("created_at")),
        })
        counts["notifications"] += 1

    return counts


def print_counts(label, counts):
    print(f"{label} finished. Newly copied documents: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
