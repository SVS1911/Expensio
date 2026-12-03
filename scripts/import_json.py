import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from pwdlib import PasswordHash

from server.db import amount_in_cents, ensure_indexes, get_db

source_path = Path(__file__).resolve().parents[1] / "db.json"
source_content = source_path.read_bytes()
source = json.loads(source_content)
source_hash = hashlib.sha256(source_content).hexdigest()
hasher = PasswordHash.recommended()
user_ids = {}

ensure_indexes()
db = get_db()
if db.legacy_imports.find_one({"_id": source_hash}):
    print("This exact db.json file was already imported; no data was changed.")
    raise SystemExit(0)

now = datetime.now(timezone.utc)
for legacy_user in source.get("users", []):
    email = str(legacy_user.get("email", "")).strip().lower()
    password = str(legacy_user.get("password", ""))
    if not email or not password:
        raise ValueError(f"Legacy user {legacy_user.get('id', '(without id)')} is missing an email or password.")

    existing = db.users.find_one({"email": email}, {"_id": 1})
    if existing:
        user_ids[str(legacy_user.get("id"))] = existing["_id"]
        continue

    user_id = str(uuid4())
    db.users.insert_one({
        "_id": user_id,
        "name": str(legacy_user.get("name") or "User").strip()[:100],
        "email": email,
        "password_hash": hasher.hash(password),
        "profile_image": None,
        "email_notifications": True,
        "created_at": now,
    })
    user_ids[str(legacy_user.get("id"))] = user_id

for legacy_expense in source.get("expenses", []):
    user_id = user_ids.get(str(legacy_expense.get("user")))
    if not user_id:
        raise ValueError(f"Expense {legacy_expense.get('id', '(without id)')} refers to an unknown legacy user.")
    is_travel = legacy_expense.get("expenseType") == "travel"
    person = str(legacy_expense.get("people") or "").strip()[:100] if is_travel else None
    person = person or None
    if person and not db.travelers.find_one({"user_id": user_id, "name_lower": person.lower()}, {"_id": 1}):
        db.travelers.insert_one({
            "_id": str(uuid4()),
            "user_id": user_id,
            "name": person,
            "name_lower": person.lower(),
            "email": "",
            "image_data": None,
            "created_at": now,
        })
    db.expenses.insert_one({
        "_id": str(uuid4()),
        "user_id": user_id,
        "title": str(legacy_expense.get("title") or "").strip()[:160],
        "amount_cents": amount_in_cents(round(float(legacy_expense["amount"]), 2)),
        "category": str(legacy_expense.get("category") or "Other")[:32],
        "expense_date": str(legacy_expense["date"])[:10],
        "description": str(legacy_expense.get("description") or "")[:1000],
        "expense_type": "travel" if is_travel else "regular",
        "people": person,
        "people_lower": person.lower() if person else None,
        "created_at": now,
    })

db.legacy_imports.insert_one({"_id": source_hash, "imported_at": now})

print(
    f"Imported {len(source.get('users', []))} users and "
    f"{len(source.get('expenses', []))} expenses. The legacy JSON file was left unchanged."
)
