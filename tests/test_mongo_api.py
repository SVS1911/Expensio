import os
import unittest
from datetime import date, timedelta

os.environ.setdefault("JWT_SECRET", "x" * 40)

import mongomock
from fastapi.testclient import TestClient

from server import db as database
from server import main


class MongoApiTests(unittest.TestCase):
    def setUp(self):
        database.set_client(mongomock.MongoClient(tz_aware=True))
        database.ensure_indexes()
        self.client = TestClient(main.app)
        response = self.client.post(
            "/api/auth/register",
            json={"name": "Asha", "email": "Asha@Example.com", "password": "password123"},
        )
        self.assertEqual(response.status_code, 201)
        self.token = response.json()["token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def tearDown(self):
        database.set_client(None)

    def expense(self, **overrides):
        body = {"title": "Lunch", "amount": 120.5, "category": "Food", "date": date.today().isoformat()}
        body.update(overrides)
        return self.client.post("/api/expenses", json=body, headers=self.headers)

    def test_register_login_and_duplicate_email(self):
        duplicate = self.client.post(
            "/api/auth/register",
            json={"name": "Other", "email": "asha@example.com", "password": "password123"},
        )
        self.assertEqual(duplicate.status_code, 409)
        login = self.client.post("/api/auth/login", json={"email": "ASHA@example.com", "password": "password123"})
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json()["user"]["email"], "asha@example.com")
        bad = self.client.post("/api/auth/login", json={"email": "asha@example.com", "password": "wrong-password"})
        self.assertEqual(bad.status_code, 401)

    def test_requires_authentication(self):
        self.assertEqual(self.client.get("/api/expenses").status_code, 401)

    def test_expense_crud_and_daily_totals(self):
        created = self.expense()
        self.assertEqual(created.status_code, 201)
        expense_id = created.json()["id"]
        self.assertEqual(created.json()["amount"], 120.5)
        self.expense(title="Tea", amount=10.25)

        listing = self.client.get("/api/expenses", headers=self.headers).json()
        self.assertEqual(len(listing), 2)

        profile = self.client.get("/api/profile", headers=self.headers).json()
        self.assertEqual(profile["dailyExpenseTotals"], [{"date": date.today().isoformat(), "total": 130.75}])

        patched = self.client.patch(f"/api/expenses/{expense_id}", json={"amount": 99}, headers=self.headers)
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.json()["amount"], 99)

        self.assertEqual(self.client.delete(f"/api/expenses/{expense_id}", headers=self.headers).status_code, 204)
        self.assertEqual(self.client.delete(f"/api/expenses/{expense_id}", headers=self.headers).status_code, 404)

    def test_future_dates_and_bad_category_rejected(self):
        future = (date.today() + timedelta(days=2)).isoformat()
        self.assertEqual(self.expense(date=future).status_code, 400)
        self.assertEqual(self.expense(category="Nope").status_code, 400)

    def test_spending_limit_is_enforced(self):
        put = self.client.put("/api/settings", json={"expenseLimit": 100}, headers=self.headers)
        self.assertEqual(put.json(), {"expenseLimit": 100.0, "travelLimit": None})
        self.assertEqual(self.expense(amount=60).status_code, 201)
        over = self.expense(amount=50)
        self.assertEqual(over.status_code, 400)
        self.assertIn("spending limit", over.json()["detail"])
        # Raising only the travel limit keeps the expense limit.
        put = self.client.put("/api/settings", json={"travelLimit": 500}, headers=self.headers)
        self.assertEqual(put.json(), {"expenseLimit": 100.0, "travelLimit": 500.0})

    def test_travelers_and_travel_expenses(self):
        no_traveler = self.expense(expenseType="travel", people="Ravi")
        self.assertEqual(no_traveler.status_code, 400)

        created = self.client.post("/api/travelers", json={"name": "Ravi", "email": "Ravi@x.com"}, headers=self.headers)
        self.assertEqual(created.status_code, 201)
        again = self.client.post("/api/travelers", json={"name": "ravi", "email": "new@x.com"}, headers=self.headers)
        self.assertEqual(again.status_code, 201)
        self.assertEqual(again.json()["id"], created.json()["id"])
        self.assertEqual(again.json()["email"], "new@x.com")
        self.assertEqual(len(self.client.get("/api/travelers", headers=self.headers).json()), 1)

        trip = self.expense(expenseType="travel", people="RAVI", title="Cab")
        self.assertEqual(trip.status_code, 201)
        self.assertEqual(trip.json()["people"], "RAVI")

    def test_notifications_flow(self):
        self.expense()
        data = self.client.get("/api/notifications", headers=self.headers).json()
        self.assertEqual(data["unreadCount"], 1)
        notification_id = data["items"][0]["id"]
        self.assertEqual(
            self.client.patch(f"/api/notifications/{notification_id}/read", headers=self.headers).status_code, 200
        )
        self.assertEqual(self.client.get("/api/notifications", headers=self.headers).json()["unreadCount"], 0)
        self.expense(title="Another")
        self.client.patch("/api/notifications/read-all", headers=self.headers)
        self.assertEqual(self.client.get("/api/notifications", headers=self.headers).json()["unreadCount"], 0)

    def test_profile_update_and_delete_removes_all_data(self):
        self.client.post("/api/travelers", json={"name": "Ravi", "email": "r@x.com"}, headers=self.headers)
        self.expense()
        self.client.put("/api/settings", json={"expenseLimit": 1000}, headers=self.headers)

        updated = self.client.patch(
            "/api/profile",
            json={"name": "Asha K", "email": "asha@example.com", "emailNotifications": False},
            headers=self.headers,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["name"], "Asha K")
        self.assertFalse(updated.json()["emailNotifications"])

        self.assertEqual(self.client.delete("/api/profile", headers=self.headers).status_code, 204)
        db = database.get_db()
        for name in ("users", "expenses", "travelers", "notifications", "user_settings"):
            self.assertEqual(db[name].count_documents({}), 0, name)
        self.assertEqual(self.client.get("/api/expenses", headers=self.headers).status_code, 401)


if __name__ == "__main__":
    unittest.main()
