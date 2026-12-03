import os
import re
import bcrypt
import base64
import html
from datetime import date as Date
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

import jwt
from aiosmtplib import send as send_email
from aiosmtplib.errors import SMTPException
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.errors import DuplicateKeyError, PyMongoError

from server.db import amount_in_cents, cents_to_amount, ensure_indexes, get_db, total_cents

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(days=7)
CATEGORIES = {"Academic", "Food", "Travel", "Shopping", "Bills", "Entertainment", "Other"}
EMAIL_PATTERN = r"[^\s@]+@[^\s@]+\.[^\s@]+"
PASSWORD_HASHER = PasswordHash.recommended()
bearer = HTTPBearer(auto_error=False)
app = FastAPI(title="Expense Tracker API")

# Normalize configured origins and remove trailing slashes.
_raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173")
_allowed_origins = []
for _origin in _raw_origins.split(","):
    _origin = _origin.strip().rstrip("/")
    if not _origin:
        continue
    if not _origin.startswith(("http://", "https://")):
        _origin = f"https://{_origin}"
    _allowed_origins.append(_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    messages = [error["msg"] for error in exc.errors()]
    return JSONResponse(status_code=422, content={"error": "; ".join(messages)})


@app.exception_handler(DuplicateKeyError)
async def database_conflict(_request: Request, _exc: DuplicateKeyError):
    return JSONResponse(status_code=409, content={"error": "That email address or record is already in use."})


@app.exception_handler(PyMongoError)
async def database_unavailable(_request: Request, exc: PyMongoError):
    print(f"MongoDB error: {exc.__class__.__name__}: {exc}")
    return JSONResponse(status_code=503, content={"error": "The database is unavailable. Please try again shortly."})


class LoginInput(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


class RegistrationInput(LoginInput):
    name: str = Field(min_length=1, max_length=100)


class ExpenseInput(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    amount: float = Field(gt=0, le=9999999999.99)
    category: str = Field(min_length=1, max_length=32)
    date: Date
    description: str = Field(default="", max_length=1000)
    expenseType: str = Field(default="regular", pattern="^(regular|travel)$")
    people: str | None = Field(default=None, max_length=100)


class ExpenseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    amount: float | None = Field(default=None, gt=0, le=9999999999.99)
    category: str | None = Field(default=None, min_length=1, max_length=32)
    date: Date | None = None
    description: str | None = Field(default=None, max_length=1000)
    expenseType: str | None = Field(default=None, pattern="^(regular|travel)$")
    people: str | None = Field(default=None, max_length=100)


class TravelerInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    image: str | None = Field(default=None, max_length=7_000_000)


class SettingsInput(BaseModel):
    expenseLimit: float | None = Field(default=None, gt=0, le=9999999999.99)
    travelLimit: float | None = Field(default=None, gt=0, le=9999999999.99)


class ProfileInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    emailNotifications: bool = True
    image: str | None = Field(default=None, max_length=7_000_000)
    currentPassword: str | None = Field(default=None, max_length=128)
    newPassword: str | None = Field(default=None, min_length=8, max_length=128)


@app.on_event("startup")
def startup():
    if not JWT_SECRET or len(JWT_SECRET) < 32:
        raise RuntimeError("JWT_SECRET must be set to a random value with at least 32 characters.")
    ensure_indexes()


def now_utc():
    return datetime.now(timezone.utc)


def public_user(row):
    return {
        "id": str(row["_id"] if "_id" in row else row["id"]),
        "name": row["name"],
        "email": row["email"],
        "emailNotifications": bool(row.get("email_notifications", True)),
    }


def session_for(row):
    now = now_utc()
    user = public_user(row)
    token = jwt.encode({"sub": user["id"], "iat": now, "exp": now + TOKEN_LIFETIME}, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return {"user": user, "token": token}


def current_user(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please log in to continue.")
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user_id = str(UUID(payload["sub"]))
    except (InvalidTokenError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your session has expired. Please log in again.")
    user = get_db().users.find_one({"_id": user_id}, {"_id": 1})
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please log in to continue.")
    return user["_id"]


UserId = Annotated[str, Depends(current_user)]


def expense_from_doc(doc):
    return {
        "id": str(doc["_id"]),
        "title": doc["title"],
        "amount": cents_to_amount(doc["amount_cents"]),
        "category": doc["category"],
        "date": doc["expense_date"],
        "description": doc.get("description", ""),
        "expenseType": doc["expense_type"],
        **({"people": doc["people"]} if doc.get("people") else {}),
    }


def traveler_from_doc(doc):
    return {"id": str(doc["_id"]), "name": doc["name"], "email": doc.get("email", ""), "image": doc.get("image_data")}


def notification_from_doc(doc):
    created = doc["created_at"]
    return {
        "id": str(doc["_id"]),
        "kind": doc["kind"],
        "title": doc["title"],
        "message": doc["message"],
        "emailStatus": doc.get("email_status", "not_sent"),
        "isRead": bool(doc.get("is_read", False)),
        "createdAt": created.isoformat() if isinstance(created, datetime) else created,
    }


def add_notification(db, user_id, kind, title, message):
    notification_id = str(uuid4())
    db.notifications.insert_one({
        "_id": notification_id,
        "user_id": str(user_id),
        "kind": kind,
        "title": title,
        "message": message,
        "email_status": "not_sent",
        "is_read": False,
        "created_at": now_utc(),
    })
    return notification_id


def find_traveler(db, user_id, name):
    return db.travelers.find_one({"user_id": str(user_id), "name_lower": name.strip().lower()})


async def send_email_message(recipient, subject, body, html_body=None):
    smtp_host = os.getenv("SMTP_HOST")
    mail_from = os.getenv("MAIL_FROM")
    if not smtp_host or not mail_from:
        raise HTTPException(503, "Email is not configured. Set SMTP_HOST and MAIL_FROM on the server.")
    try:
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError as error:
        raise HTTPException(503, "SMTP_PORT must be a valid port number.") from error
    if not 1 <= smtp_port <= 65535:
        raise HTTPException(503, "SMTP_PORT must be between 1 and 65535.")

    def tls_override(name):
        value = os.getenv(name, "").strip().lower()
        if not value:
            return None
        if value not in {"true", "false"}:
            raise HTTPException(503, f"{name} must be true or false.")
        return value == "true"

    use_tls_override = tls_override("SMTP_USE_TLS")
    start_tls_override = tls_override("SMTP_START_TLS")
    if use_tls_override is True and start_tls_override is True:
        raise HTTPException(503, "Enable either SMTP_USE_TLS or SMTP_START_TLS, not both.")
    if use_tls_override is True:
        use_tls, start_tls = True, False
    elif start_tls_override is True:
        use_tls, start_tls = False, True
    else:
        use_tls = use_tls_override if use_tls_override is not None else smtp_port == 465
        start_tls = start_tls_override if start_tls_override is not None else smtp_port != 465

    message = EmailMessage()
    message["From"] = mail_from
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    if html_body:
        message.add_alternative(html_body, subtype="html")
    try:
        await send_email(
            message,
            hostname=smtp_host,
            port=smtp_port,
            username=os.getenv("SMTP_USER") or None,
            password=os.getenv("SMTP_PASSWORD") or None,
            use_tls=use_tls,
            start_tls=start_tls,
            timeout=15,
        )
    except (OSError, SMTPException, ValueError) as error:
        print(f"Email delivery failed for {recipient}. Check the SMTP host, port, and credentials.")
        raise HTTPException(502, "Could not send the email. Check the SMTP configuration and try again.") from error


def expense_display_date(value):
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, Date):
        return value.strftime("%d %b %Y")
    try:
        return Date.fromisoformat(str(value)).strftime("%d %b %Y")
    except ValueError:
        return str(value)


def build_travel_expense_bill(name, sender_name, expenses, total, bill_date, period):
    rows = [
        (
            expense_display_date(expense["date"]),
            str(expense["title"]),
            str(expense["category"]),
            f"₹{float(expense['amount']):.2f}",
            str(expense.get("description") or ""),
        )
        for expense in expenses
    ]
    name = str(name)
    sender_name = str(sender_name)
    text_rows = "\n".join(
        f"{date:<12} | {description:<28} | {amount}"
        + (f" | Note: {note}" if note else "")
        for date, description, _category, amount, note in rows
    )
    body = (
        f"Hello {name},\n\n"
        "Here is your detailed travel expense statement.\n\n"
        "TRAVEL EXPENSE BILL\n\n"
        f"Bill Date: {bill_date}\n"
        f"Expense Period: {period}\n"
        f"Prepared For: {name}\n\n"
        f"Sent By: {sender_name}\n\n"
        "EXPENSE BREAKDOWN\n"
        "Date         | Description                  | Amount\n"
        "-------------|------------------------------|----------\n"
        f"{text_rows}\n\n"
        "BILL SUMMARY\n"
        f"Total Expenses: ₹{total:.2f}\n"
        f"Number of Transactions: {len(rows)}\n\n"
        f"TOTAL AMOUNT: ₹{total:.2f}\n\n"
        "This statement contains all expenses recorded and assigned to you during the selected travel period.\n\n"
        "Thank you!\n\n"
        "Travel Expense Manager\n"
        "Your Personal Expense Management System"
    )
    escape = html.escape
    html_rows = "".join(
        "<tr>"
        f"<td>{escape(date)}</td><td>{escape(description)}</td>"
        f"<td>{escape(category)}</td><td style=\"text-align:right\">{escape(amount)}</td>"
        + (f"<td>{escape(note)}</td>" if note else "<td></td>")
        + "</tr>"
        for date, description, category, amount, note in rows
    )
    html_body = (
        "<!doctype html><html><body style=\"font-family:Arial,sans-serif;color:#222;line-height:1.55\">"
        f"<p>Hello {escape(name)},</p>"
        "<p>Here is your detailed travel expense statement.</p>"
        "<h2>TRAVEL EXPENSE BILL</h2>"
        "<p>"
        f"<strong>Bill Date:</strong> {escape(bill_date)}<br>"
        f"<strong>Expense Period:</strong> {escape(period)}<br>"
        f"<strong>Prepared For:</strong> {escape(name)}<br>"
        f"<strong>Sent By:</strong> {escape(sender_name)}</p>"
        "<h3>Expense Breakdown</h3>"
        "<table style=\"border-collapse:collapse;width:100%\">"
        "<thead><tr><th style=\"text-align:left;border-bottom:1px solid #999;padding:8px\">Date</th>"
        "<th style=\"text-align:left;border-bottom:1px solid #999;padding:8px\">Description</th>"
        "<th style=\"text-align:left;border-bottom:1px solid #999;padding:8px\">Category</th>"
        "<th style=\"text-align:right;border-bottom:1px solid #999;padding:8px\">Amount</th>"
        "<th style=\"text-align:left;border-bottom:1px solid #999;padding:8px\">Notes</th></tr></thead>"
        f"<tbody>{html_rows}</tbody></table>"
        "<h3>BILL SUMMARY</h3>"
        "<table style=\"border-collapse:collapse\">"
        "<tr><td style=\"padding:4px 20px 4px 0\">Total Expenses</td>"
        f"<td style=\"padding:4px\">₹{total:.2f}</td></tr>"
        "<tr><td style=\"padding:4px 20px 4px 0\">Number of Transactions</td>"
        f"<td style=\"padding:4px\">{len(rows)}</td></tr></table>"
        f"<p><strong>TOTAL AMOUNT: ₹{total:.2f}</strong></p>"
        "<p>This statement contains all expenses recorded and assigned to you during the selected travel period.</p>"
        "<p>Thank you!</p><p><strong>Travel Expense Manager</strong><br>"
        "Your Personal Expense Management System</p></body></html>"
    )
    return body, html_body


def validated_image_data(value, label):
    if value is None:
        return None
    match = re.fullmatch(r"data:image/(?:png|jpeg|webp);base64,([A-Za-z0-9+/]+={0,2})", value)
    if not match:
        raise HTTPException(400, f"{label} must be a PNG, JPEG, or WebP image.")
    try:
        image_bytes = base64.b64decode(match.group(1), validate=True)
    except ValueError as error:
        raise HTTPException(400, f"The {label.lower()} is not valid base64 data.") from error
    if not image_bytes or len(image_bytes) > 5 * 1024 * 1024:
        raise HTTPException(400, f"{label}s must be between 1 byte and 5 MB.")
    return value


def validated_traveler_image(value):
    return validated_image_data(value, "Traveler photo")


def validated_profile_image(value):
    return validated_image_data(value, "Profile photo")




def profile_payload(db, user_doc):
    daily_rows = db.expenses.aggregate([
        {"$match": {"user_id": str(user_doc["_id"]), "expense_type": "regular"}},
        {"$group": {"_id": "$expense_date", "total": {"$sum": "$amount_cents"}}},
        {"$sort": {"_id": -1}},
    ])
    profile = public_user(user_doc)
    profile["image"] = user_doc.get("profile_image")
    profile["dailyExpenseTotals"] = [
        {"date": item["_id"], "total": cents_to_amount(item["total"])} for item in daily_rows
    ]
    return profile


@app.get("/api/health")
def health():
    get_db().command("ping")
    return {"status": "ok"}


@app.post("/api/auth/register", status_code=201)
def register(payload: RegistrationInput):
    name = payload.name.strip()
    email = payload.email.strip().lower()
    if not name:
        raise HTTPException(400, "Enter your name.")
    if not re.fullmatch(EMAIL_PATTERN, email):
        raise HTTPException(400, "Enter a valid email address.")
    if len(payload.password) < 8:
        raise HTTPException(400, "Password must contain at least 8 characters.")
    user = {
        "_id": str(uuid4()),
        "name": name,
        "email": email,
        "password_hash": PASSWORD_HASHER.hash(payload.password),
        "profile_image": None,
        "email_notifications": True,
        "created_at": now_utc(),
    }
    try:
        get_db().users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(409, "Email already registered.")
    return session_for(user)


@app.post("/api/auth/login")
def login(payload: LoginInput):
    email = payload.email.strip().lower()
    db = get_db()
    user = db.users.find_one({"email": email})
    if user is None:
        raise HTTPException(401, "Invalid email or password.")
    encoded_password = user["password_hash"]
    if encoded_password.startswith(("$2a$", "$2b$", "$2y$")):
        password_matches = bcrypt.checkpw(payload.password.encode()[:72], encoded_password.encode())
        if password_matches:
            db.users.update_one({"_id": user["_id"]}, {"$set": {"password_hash": PASSWORD_HASHER.hash(payload.password)}})
    else:
        password_matches = PASSWORD_HASHER.verify(payload.password, encoded_password)
    if not password_matches:
        raise HTTPException(401, "Invalid email or password.")
    return session_for(user)


@app.get("/api/profile")
def get_profile(user_id: UserId):
    db = get_db()
    user = db.users.find_one({"_id": user_id})
    if user is None:
        raise HTTPException(404, "Profile not found.")
    return profile_payload(db, user)


@app.patch("/api/profile")
def update_profile(payload: ProfileInput, user_id: UserId):
    name = payload.name.strip()
    email = payload.email.strip().lower()
    if not name:
        raise HTTPException(400, "Enter your name.")
    if not re.fullmatch(EMAIL_PATTERN, email):
        raise HTTPException(400, "Enter a valid email address.")
    db = get_db()
    existing = db.users.find_one({"_id": user_id})
    if existing is None:
        raise HTTPException(404, "Profile not found.")
    image = (
        validated_profile_image(payload.image)
        if "image" in payload.model_fields_set
        else existing.get("profile_image")
    )
    changes = {
        "name": name,
        "email": email,
        "email_notifications": payload.emailNotifications,
        "profile_image": image,
    }
    if payload.newPassword:
        if not payload.currentPassword or not PASSWORD_HASHER.verify(payload.currentPassword, existing["password_hash"]):
            raise HTTPException(400, "Enter your current password to change it.")
        changes["password_hash"] = PASSWORD_HASHER.hash(payload.newPassword)
    try:
        db.users.update_one({"_id": user_id}, {"$set": changes})
    except DuplicateKeyError:
        raise HTTPException(409, "Email already registered.")
    return profile_payload(db, db.users.find_one({"_id": user_id}))


@app.delete("/api/profile", status_code=204)
def delete_profile(user_id: UserId):
    db = get_db()
    result = db.users.delete_one({"_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(404, "Profile not found.")
    # MongoDB has no foreign keys, so remove the user's data explicitly.
    db.expenses.delete_many({"user_id": user_id})
    db.travelers.delete_many({"user_id": user_id})
    db.notifications.delete_many({"user_id": user_id})
    db.user_settings.delete_one({"_id": user_id})


@app.get("/api/expenses")
def get_expenses(user_id: UserId):
    rows = get_db().expenses.find({"user_id": user_id}).sort([("expense_date", DESCENDING), ("created_at", DESCENDING)])
    return [expense_from_doc(row) for row in rows]


def spending_limit_cents(db, user_id, expense_type):
    settings = db.user_settings.find_one({"_id": user_id}) or {}
    return settings.get("travel_limit_cents" if expense_type == "travel" else "expense_limit_cents")


@app.post("/api/expenses", status_code=201)
def create_expense(payload: ExpenseInput, user_id: UserId):
    values = payload.model_dump()
    amount_cents = amount_in_cents(values["amount"])
    if amount_cents <= 0:
        raise HTTPException(400, "Amount must be at least ₹0.01.")
    values["title"] = values["title"].strip()
    values["description"] = values["description"].strip()
    if not values["title"]:
        raise HTTPException(400, "Enter an expense title.")
    if values["category"] not in CATEGORIES:
        raise HTTPException(400, "Select a valid expense category.")
    if values["date"] > Date.today():
        raise HTTPException(400, "Future dates are not allowed.")
    values["people"] = values["people"].strip() if values["people"] else None
    if values["expenseType"] == "travel" and not values["people"]:
        raise HTTPException(400, "Select a valid traveler.")

    db = get_db()
    if values["expenseType"] == "travel" and find_traveler(db, user_id, values["people"]) is None:
        raise HTTPException(400, "Choose a traveler from your saved traveler list.")
    limit = spending_limit_cents(db, user_id, values["expenseType"])
    if limit is not None and total_cents(db, user_id, values["expenseType"]) + amount_cents > limit:
        spending_type = "travel" if values["expenseType"] == "travel" else "regular"
        raise HTTPException(
            400,
            f"This expense would exceed your {spending_type} spending limit of ₹{cents_to_amount(limit):.2f}.",
        )
    doc = {
        "_id": str(uuid4()),
        "user_id": user_id,
        "title": values["title"],
        "amount_cents": amount_cents,
        "category": values["category"],
        "expense_date": values["date"].isoformat(),
        "description": values["description"],
        "expense_type": values["expenseType"],
        "people": values["people"],
        "people_lower": values["people"].lower() if values["people"] else None,
        "created_at": now_utc(),
    }
    db.expenses.insert_one(doc)
    detail = f"{values['title']} for ₹{cents_to_amount(amount_cents):.2f} was added."
    add_notification(db, user_id, "expense_added", "Expense added", detail)
    return expense_from_doc(doc)


@app.patch("/api/expenses/{expense_id}")
def update_expense(expense_id: UUID, payload: ExpenseUpdate, user_id: UserId):
    changes = payload.model_dump(exclude_unset=True)
    db = get_db()
    row = db.expenses.find_one({"_id": str(expense_id), "user_id": user_id})
    if row is None:
        raise HTTPException(404, "Expense not found.")
    values = expense_from_doc(row)
    values.update(changes)
    if any(values.get(field) is None for field in ("title", "amount", "category", "date", "expenseType")):
        raise HTTPException(400, "Expense title, amount, category, date, and type are required.")
    amount_cents = amount_in_cents(values["amount"])
    if amount_cents <= 0:
        raise HTTPException(400, "Amount must be at least ₹0.01.")
    values["title"] = values["title"].strip()
    values["description"] = (values.get("description") or "").strip()
    values["people"] = (values.get("people") or "").strip() or None
    if isinstance(values["date"], str):
        values["date"] = Date.fromisoformat(values["date"])
    if not values["title"] or values["category"] not in CATEGORIES:
        raise HTTPException(400, "Enter a valid expense title and category.")
    if values["date"] > Date.today():
        raise HTTPException(400, "Future dates are not allowed.")
    limit = spending_limit_cents(db, user_id, values["expenseType"])
    if limit is not None and total_cents(db, user_id, values["expenseType"], exclude_id=expense_id) + amount_cents > limit:
        raise HTTPException(400, f"This change would exceed your spending limit of ₹{cents_to_amount(limit):.2f}.")
    if values["expenseType"] == "travel":
        if not values["people"]:
            raise HTTPException(400, "Select a valid traveler.")
        if find_traveler(db, user_id, values["people"]) is None:
            raise HTTPException(400, "Choose a traveler from your saved traveler list.")
    update = {
        "title": values["title"],
        "amount_cents": amount_cents,
        "category": values["category"],
        "expense_date": values["date"].isoformat(),
        "description": values["description"],
        "expense_type": values["expenseType"],
        "people": values["people"],
        "people_lower": values["people"].lower() if values["people"] else None,
    }
    db.expenses.update_one({"_id": str(expense_id), "user_id": user_id}, {"$set": update})
    return expense_from_doc(db.expenses.find_one({"_id": str(expense_id)}))


@app.delete("/api/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: UUID, user_id: UserId):
    result = get_db().expenses.delete_one({"_id": str(expense_id), "user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(404, "Expense not found.")


@app.get("/api/travelers")
def get_travelers(user_id: UserId):
    rows = get_db().travelers.find({"user_id": user_id}).sort("name_lower", 1)
    return [traveler_from_doc(row) for row in rows]


@app.post("/api/travelers", status_code=201)
def create_traveler(payload: TravelerInput, user_id: UserId):
    name = payload.name.strip()
    email = payload.email.strip().lower()
    if not name:
        raise HTTPException(400, "Enter a traveler name.")
    if not re.fullmatch(EMAIL_PATTERN, email):
        raise HTTPException(400, "Enter a valid traveler email address.")
    image = validated_traveler_image(payload.image)
    db = get_db()
    existing = find_traveler(db, user_id, name)
    if existing:
        changes = {"email": email}
        if image is not None:
            changes["image_data"] = image
        db.travelers.update_one({"_id": existing["_id"]}, {"$set": changes})
        return traveler_from_doc(db.travelers.find_one({"_id": existing["_id"]}))
    doc = {
        "_id": str(uuid4()),
        "user_id": user_id,
        "name": name,
        "name_lower": name.lower(),
        "email": email,
        "image_data": image,
        "created_at": now_utc(),
    }
    try:
        db.travelers.insert_one(doc)
    except DuplicateKeyError:
        raise HTTPException(409, "That traveler is already on your list.")
    return traveler_from_doc(doc)


@app.post("/api/travelers/{traveler_id}/send-summary")
async def send_traveler_summary(traveler_id: UUID, user_id: UserId):
    db = get_db()
    traveler = db.travelers.find_one({"_id": str(traveler_id), "user_id": user_id})
    if traveler is None:
        raise HTTPException(404, "Traveler not found.")
    if not traveler.get("email"):
        raise HTTPException(400, "Add an email address for this traveler first.")
    sender = db.users.find_one({"_id": user_id}, {"name": 1})
    rows = list(db.expenses.find({
        "user_id": user_id,
        "expense_type": "travel",
        "people_lower": traveler["name"].lower(),
    }).sort([("expense_date", 1), ("created_at", 1)]))
    if not rows:
        raise HTTPException(400, "There are no travel expenses recorded for this person.")
    expenses = [
        {
            "title": row["title"],
            "amount": cents_to_amount(row["amount_cents"]),
            "category": row["category"],
            "date": row["expense_date"],
            "description": row.get("description", ""),
        }
        for row in rows
    ]
    total_cents_sum = sum(row["amount_cents"] for row in rows)
    total = cents_to_amount(total_cents_sum)
    dates = [expense_display_date(row["date"]) for row in expenses]
    bill_date = Date.today().strftime("%d %B %Y")
    period = dates[0] if dates[0] == dates[-1] else f"{dates[0]} – {dates[-1]}"
    subject = f"Travel expense bill for {traveler['name']}"
    body, html_body = build_travel_expense_bill(
        traveler["name"], sender["name"], expenses, total, bill_date, period
    )
    await send_email_message(traveler["email"], subject, body, html_body)
    return {"sent": True, "recipient": traveler["email"], "total": total, "expenseCount": len(expenses)}


@app.delete("/api/travelers/{traveler_id}", status_code=204)
def delete_traveler(traveler_id: UUID, user_id: UserId):
    result = get_db().travelers.delete_one({"_id": str(traveler_id), "user_id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(404, "Traveler not found.")


def settings_payload(db, user_id):
    row = db.user_settings.find_one({"_id": user_id}) or {}
    expense_limit = row.get("expense_limit_cents")
    travel_limit = row.get("travel_limit_cents")
    return {
        "expenseLimit": cents_to_amount(expense_limit) if expense_limit is not None else None,
        "travelLimit": cents_to_amount(travel_limit) if travel_limit is not None else None,
    }


@app.get("/api/settings")
def get_settings(user_id: UserId):
    return settings_payload(get_db(), user_id)


@app.put("/api/settings")
def update_settings(payload: SettingsInput, user_id: UserId):
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(400, "Provide at least one spending limit.")
    changes = {}
    for key, column in (("expenseLimit", "expense_limit_cents"), ("travelLimit", "travel_limit_cents")):
        if key not in values:
            continue
        if values[key] is None:
            changes[column] = None
            continue
        cents = amount_in_cents(values[key])
        if cents <= 0:
            raise HTTPException(400, "Spending limits must be at least ₹0.01.")
        changes[column] = cents
    db = get_db()
    db.user_settings.update_one({"_id": user_id}, {"$set": changes}, upsert=True)
    return settings_payload(db, user_id)


@app.get("/api/notifications")
def get_notifications(user_id: UserId):
    db = get_db()
    rows = db.notifications.find({"user_id": user_id}).sort("created_at", DESCENDING).limit(100)
    unread = db.notifications.count_documents({"user_id": user_id, "is_read": False})
    return {"items": [notification_from_doc(row) for row in rows], "unreadCount": unread}


@app.patch("/api/notifications/read-all")
def mark_all_notifications_read(user_id: UserId):
    get_db().notifications.update_many({"user_id": user_id, "is_read": False}, {"$set": {"is_read": True}})
    return {"updated": True}


@app.patch("/api/notifications/{notification_id}/read")
def mark_notification_read(notification_id: UUID, user_id: UserId):
    result = get_db().notifications.update_one(
        {"_id": str(notification_id), "user_id": user_id}, {"$set": {"is_read": True}}
    )
    if result.matched_count == 0:
        raise HTTPException(404, "Notification not found.")
    return {"updated": True}


frontend_directory = Path(__file__).resolve().parents[1] / "dist"
if frontend_directory.is_dir():
    app.mount("/", StaticFiles(directory=frontend_directory, html=True), name="frontend")
