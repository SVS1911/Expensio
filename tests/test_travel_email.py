import unittest
from datetime import date

from server.main import build_travel_expense_bill, expense_display_date


class TravelExpenseBillTests(unittest.TestCase):
    def test_bill_contains_requested_sections_and_totals(self):
        expenses = [
            {
                "date": date(2026, 11, 2),
                "title": "Food",
                "category": "Meals",
                "amount": 234,
                "description": "",
            },
            {
                "date": date(2026, 11, 2),
                "title": "Drinks",
                "category": "Other",
                "amount": 145,
                "description": "",
            },
        ]

        text, formatted = build_travel_expense_bill(
            "Dharini", "Ravi Sender", expenses, 379, "02 November 2026", "02 Nov 2026"
        )

        for expected in (
            "TRAVEL EXPENSE BILL",
            "Bill Date: 02 November 2026",
            "Expense Period: 02 Nov 2026",
            "Prepared For: Dharini",
            "Sent By: Ravi Sender",
            "02 Nov 2026",
            "Food",
            "₹234.00",
            "Drinks",
            "₹145.00",
            "Total Expenses: ₹379.00",
            "Number of Transactions: 2",
            "TOTAL AMOUNT: ₹379.00",
            "Travel Expense Manager",
        ):
            self.assertIn(expected, text)
        self.assertIn("<table", formatted)
        self.assertIn("<th", formatted)
        self.assertIn("Number of Transactions", formatted)

    def test_html_escapes_user_supplied_content(self):
        text, formatted = build_travel_expense_bill(
            "<Dharini>",
            "<Ravi & Sender>",
            [{
                "date": "2026-11-02",
                "title": "<Food>",
                "category": "Meals & snacks",
                "amount": 10,
                "description": "<note>",
            }],
            10,
            "02 November 2026",
            "02 Nov 2026",
        )

        self.assertIn("<Dharini>", text)
        self.assertIn("Sent By: <Ravi & Sender>", text)
        self.assertIn("&lt;Dharini&gt;", formatted)
        self.assertIn("&lt;Ravi &amp; Sender&gt;", formatted)
        self.assertIn("&lt;Food&gt;", formatted)
        self.assertIn("&lt;note&gt;", formatted)
        self.assertIn("Meals &amp; snacks", formatted)

    def test_date_formats_as_day_month_year(self):
        self.assertEqual(expense_display_date("2026-11-02"), "02 Nov 2026")


if __name__ == "__main__":
    unittest.main()
