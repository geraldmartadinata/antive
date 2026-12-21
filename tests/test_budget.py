import unittest
from datetime import date, timedelta

from antive.budget import Budget, Expense, Income, Installment, Obligation, add_months, advance, compare, spending_room
from antive.profiles import START, student, young_worker

NEXT_PAYDAY = START + timedelta(days=4)
PILOT_FIRST_INSTALLMENT = START + timedelta(days=14)


def round_two(budget):
    """Pilot round 2: move to the next payday and record a new Rp25.000 flexible expense."""
    budget, _ = advance(budget, NEXT_PAYDAY)
    budget.balance -= 25_000
    budget.expenses.append(Expense("baru", NEXT_PAYDAY, "Pengeluaran baru", 25_000))
    return budget


class PilotAnswerKeyTests(unittest.TestCase):
    """Numbers from research/pilot.md."""

    def test_round_one_spending_room(self):
        self.assertEqual(spending_room(young_worker())["room"], 600_000)
        self.assertEqual(spending_room(student())["room"], 245_000)

    def test_round_two_worker(self):
        budget = round_two(young_worker())
        self.assertEqual(budget.balance, 3_275_000)
        self.assertEqual(budget.goal.saved, 2_100_000)
        self.assertEqual(spending_room(budget)["room"], 925_000)

    def test_round_two_student(self):
        budget = round_two(student())
        self.assertEqual(budget.balance, 570_000)
        self.assertEqual(budget.goal.saved, 200_000)
        self.assertEqual(spending_room(budget)["room"], 275_000)

    def test_cash_today_shows_the_rent_shortfall(self):
        cash = compare(young_worker(), 1_500_000)["options"][0]
        self.assertEqual(cash["purchase_gap"], 900_000)
        self.assertEqual([gap["name"] for gap in cash["bill_gaps"]], ["Uang kos"])
        self.assertEqual(cash["bill_gaps"][0]["short"], 600_000)
        self.assertEqual(cash["goal_gap"], 300_000)
        self.assertFalse(cash["fits"])

    def test_waiting_for_payday_keeps_bills_paid(self):
        later = compare(young_worker(), 1_500_000)["options"][1]
        self.assertEqual(later["pay_on"], NEXT_PAYDAY)
        self.assertEqual(later["room"], 950_000)
        self.assertEqual(later["purchase_gap"], 550_000)
        self.assertEqual(later["bill_gap"], 0)

    def test_pilot_installment(self):
        terms = Installment(payment=300_000, months=6, first_due=PILOT_FIRST_INSTALLMENT, upfront=0)
        plan = compare(young_worker(), 1_500_000, terms)["options"][2]
        self.assertEqual(plan["status"], "ready")
        self.assertEqual(plan["total"], 1_800_000)
        self.assertEqual(plan["extra_cost"], 300_000)
        self.assertEqual(len(plan["payments"]), 6)
        self.assertTrue(plan["fits"])

    def test_student_installment_uses_whole_weekly_limit(self):
        terms = Installment(payment=300_000, months=6, first_due=PILOT_FIRST_INSTALLMENT, upfront=0)
        plan = compare(student(), 1_500_000, terms)["options"][2]
        self.assertEqual({payment["share_of_period_limit"] for payment in plan["payments"]}, {1.0})


class EngineTests(unittest.TestCase):
    def test_incomplete_installment_lists_missing_terms(self):
        plan = compare(young_worker(), 1_500_000, Installment(300_000, 6, None, None))["options"][2]
        self.assertEqual(plan["status"], "incomplete")
        self.assertEqual(plan["missing"], ["first_due", "upfront"])

    def test_unknown_price_is_not_evaluated(self):
        options = compare(young_worker(), None)["options"]
        self.assertEqual({option["status"] for option in options}, {"incomplete"})

    def test_small_purchase_fits(self):
        cash = compare(young_worker(), 200_000)["options"][0]
        self.assertTrue(cash["fits"])

    def test_month_end_anchor(self):
        self.assertEqual(add_months(date(2027, 1, 31), 1), date(2027, 2, 28))
        self.assertEqual(add_months(date(2027, 2, 28), 1, anchor_day=31), date(2027, 3, 31))

    def test_once_bill_is_removed_after_payment(self):
        budget, log = advance(student(), NEXT_PAYDAY)
        self.assertNotIn("praktikum", [item.id for item in budget.obligations])
        self.assertEqual([row["name"] for row in log][:1], ["Iuran praktikum"])

    def test_cannot_move_back(self):
        with self.assertRaises(ValueError):
            advance(young_worker(), START - timedelta(days=1))


    def test_saving_projection_waits_until_salary_covers_price_and_reserve(self):
        budget = Budget(date(2027, 1, 11), 0, 1_000_000, Income("Gaji", 7_500_000, date(2027, 1, 25)), [
            Obligation("rutin", "Kebutuhan rutin", 3_000_000, date(2027, 2, 1), "monthly"),
        ])
        for buffer, periods, expected in ((0, 9, date(2027, 9, 25)), (2_000_000, 10, date(2027, 10, 25))):
            with self.subTest(buffer=buffer):
                saving = compare(budget, 30_000_000, buffer=buffer)["saving_plan"]
                self.assertEqual((saving["on"], saving["periods"]), (expected, periods))
                self.assertGreaterEqual(saving["available"], 30_000_000)

    def test_saving_funded_on_the_first_payday_matches_the_cash_option(self):
        payday = date(2027, 1, 25)
        budget = Budget(date(2027, 1, 11), 0, 2_000_000, Income("Gaji", 10_000_000, payday))
        result = compare(budget, 6_000_000)
        self.assertEqual(result["saving_plan"]["on"], payday)
        self.assertTrue(result["options"][1]["fits"])


if __name__ == "__main__":
    unittest.main()
