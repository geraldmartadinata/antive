"""A person's own budget in the browser must follow the Python engine as real days pass."""
from dataclasses import asdict, replace
from datetime import date, timedelta
import json
from pathlib import Path
import random
import shutil
import subprocess
import unittest

from fastapi.testclient import TestClient

from antive.budget import Budget, Expense, Goal, Income, Obligation, add_months, advance, spending_room
from app import app
from backend.app import PurchaseIn, check_view

ENGINE = Path(__file__).resolve().parents[1] / "design/antive-v2/local-budget.js"
RUNNER = """
const fs = require('node:fs'), vm = require('node:vm');
const context = vm.createContext({window:{}});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), context);
const cases = vm.runInContext('JSON', context).parse(fs.readFileSync(0, 'utf8')), engine = context.window.AntiveLocalBudget;
const attempt = run => { try { return run(); } catch (error) { return {error:error.message}; } };
process.stdout.write(JSON.stringify(cases.map(c => c.start
  ? attempt(() => engine.start(c.start, c.today, '2026-12-01T00:00:00.000Z'))
  : {own:engine.own(c.base, c.moves, c.to), check:engine.ownCheck(c.base, c.moves, c.to, c.purchase),
     again:engine.own(engine.rebase(c.base, c.moves, c.to, c.patch, c.later), c.moves, c.to)})));
"""


def run(cases):
    done = subprocess.run(["node", "-e", RUNNER, str(ENGINE)], capture_output=True, text=True, encoding="utf-8",
                          input=json.dumps(cases, default=lambda day: day.isoformat()))
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


plain = lambda value: json.loads(json.dumps(value, default=lambda day: day.isoformat()))


@unittest.skipUnless(shutil.which("node"), "Node is needed to run the browser engine")
class OwnBudgetTests(unittest.TestCase):
    def test_days_passing_match_python_for_random_budgets(self):
        rng = random.Random(1216)
        cases, expected = [], []
        for _ in range(300):
            day = date(2026, 1, 1) + timedelta(days=rng.randrange(800))
            to = day + timedelta(days=rng.choice([0, 1, 6, 7, 8, 29, 31, 62, 200, 400]))
            every = rng.choice(["weekly", "monthly"])
            latest = day + timedelta(days=7) if every == "weekly" else add_months(day, 1)
            payday = day + timedelta(days=rng.randint(1, (latest - day).days))
            budget = Budget(
                today=day, balance=rng.randrange(0, 5_000_000), flex_limit=rng.randrange(0, 2_000_000),
                income=Income("Pemasukan", rng.randrange(0, 6_000_000), payday, every),
                obligations=[Obligation(f"b{i}", f"Tagihan {i}", rng.randrange(1, 900_000), day + timedelta(days=rng.randint(1, 45)),
                                        rng.choice(["once", "weekly", "monthly"]), rng.choice(["bill", "saving"])) for i in range(rng.randint(0, 5))],
                goal=rng.choice([None, Goal("Dana", rng.randrange(0, 500_000), 1_000_000)]), expenses=[])
            base = {"version": 2, "as_of": day, "set_at": "2026-01-01T08:00:00.000Z",
                    **{key: asdict(budget)[key] for key in ("balance", "flex_limit", "income", "obligations", "goal")}}
            payments = [{"id": f"beli-x-{i}", "name": f"Cicilan {i}", "due": day + timedelta(days=30 * i + 5), "amount": 90_000}
                        for i in range(rng.choice([0, 0, 3]))]
            spends = [{"on": day + timedelta(days=rng.randint(0, (to - day).days)), "amount": rng.randrange(1, 300_000),
                       "bucket": rng.choice(["flexible", "essential"]),
                       "at": rng.choice(["2025-12-31T00:00:00.000Z", "2026-01-01T09:00:00.000Z"])} for _ in range(rng.randint(0, 6))]
            purchase = PurchaseIn(item="Sepatu", price=rng.randrange(10_000, 3_000_000), payment_method="installment",
                                  installment={"payment": 100_000, "months": 4, "upfront": 50_000, "first_due": to + timedelta(days=9)}).model_dump(mode="json")
            # Python: instalments are ordinary one-off bills; spending lowers the balance when it came after the budget was set.
            native, _ = advance(replace(budget, obligations=budget.obligations + [
                Obligation(row["id"], row["name"], row["amount"], row["due"], "once", "bill") for row in payments]), to)
            native = replace(native, balance=native.balance - sum(s["amount"] for s in spends if s["at"] > base["set_at"]),
                             expenses=[Expense(f"s{i}", s["on"], "x", s["amount"], s["bucket"]) for i, s in enumerate(spends)])
            cases.append({"base": base, "moves": {"spends": spends, "payments": payments}, "to": to,
                          "later": "2030-01-01T00:00:00.000Z", "patch": {}, "purchase": purchase})
            expected.append(plain({"room": spending_room(native), "comparison": check_view(native, purchase)["comparison"]}))
        for index, (row, want) in enumerate(zip(run(cases), expected)):
            with self.subTest(index):
                self.assertEqual(row["own"]["budget"], want["room"])
                self.assertEqual(row["check"]["comparison"], want["comparison"])
                self.assertEqual(row["again"]["budget"], want["room"], "saving an unrelated edit must not move the money")

    def test_setup_rejects_impossible_budgets(self):
        good = {"balance": 500_000, "flex_limit": 200_000,
                "income": {"name": "Pemasukan", "amount": 350_000, "next_on": "2026-12-28", "every": "weekly"}}
        bad = [{**good, "balance": 1.5}, {**good, "flex_limit": -1}, {**good, "extra": 1},
               {**good, "income": {**good["income"], "next_on": "2026-12-25"}},
               {**good, "income": {**good["income"], "next_on": "2027-01-05"}},
               {**good, "income": {**good["income"], "every": "daily"}}]
        rows = run([{"start": case, "today": "2026-12-25"} for case in [good, *bad]])
        self.assertEqual(rows[0]["income"]["next_on"], "2026-12-28")
        self.assertTrue(all("error" in row for row in rows[1:]), rows)


class StatelessParseTests(unittest.TestCase):
    def test_public_server_reads_text_without_a_profile(self):
        client = TestClient(app)
        response = client.post("/api/parse", json={"text": "mau beli sepatu 275 ribu bayar tunai", "today": "2026-12-25"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["draft"]["price"], 275_000)
        self.assertEqual(client.post("/api/parse", json={"text": "x"}).status_code, 422)


if __name__ == "__main__":
    unittest.main()
