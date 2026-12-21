"""Keep the public browser-only simulation in sync with the Python budget engine."""
from dataclasses import asdict
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from antive.budget import Goal, spending_room
from antive.profiles import TEMPLATES
from backend.app import PurchaseIn, check_view


@unittest.skipUnless(shutil.which("node"), "Node is needed for the browser-engine parity test")
class BrowserBudgetParity(unittest.TestCase):
    def test_custom_budget_views_and_checks_match_native_python(self):
        fixtures = []
        for persona, (name, make) in TEMPLATES.items():
            seed = make()
            baseline = {
                "id": persona, "name": name, "template": persona,
                "settings": asdict(seed), "budget": spending_room(seed),
            }
            for limit in (0, 450_000, 1_000_000_000_000):
                budget = make()
                budget.flex_limit = limit
                budget.goal = Goal("Test goal", 110_000, 400_000)
                if limit == 0:
                    budget.obligations = []
                overrides = {"flex_limit": limit, "goal": asdict(budget.goal)}
                if limit == 0:
                    overrides["obligations"] = []
                for method, terms in (
                    ("cash", None),
                    (None, {"payment": 50_000, "months": 2, "upfront": 25_000, "first_due": seed.today.isoformat()}),
                    ("paylater", {"payment": 50_000, "months": 12, "upfront": 25_000, "first_due": "2027-01-31"}),
                    ("credit", {"payment": 180_000, "first_due": "2027-01-31"}),
                    ("installment", {"payment": 50_000, "months": 60, "upfront": 25_000, "first_due": "2027-01-31"}),
                ):
                    purchase = PurchaseIn(item="Test", price=150_000, installment=terms,
                                          payment_method=method, cash_buffer=125_000).model_dump(mode="json")
                    fixtures.append({
                        "seed": baseline, "overrides": overrides, "purchase": purchase,
                        "profile": {**baseline, "settings": asdict(budget), "budget": spending_room(budget)},
                        "check": check_view(budget, purchase),
                    })
        cases = json.loads(json.dumps(fixtures, default=lambda d: d.isoformat()))
        runner = """
        const fs = require('node:fs'), vm = require('node:vm');
        const context = vm.createContext({window:{}});
        vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), context);
        context.casesJSON = fs.readFileSync(0, 'utf8');
        process.stdout.write(vm.runInContext(`JSON.stringify(JSON.parse(casesJSON).map(c => {
          const profile = window.AntiveLocalBudget.profile(c.seed, c.overrides);
          return { profile, check:window.AntiveLocalBudget.check(profile, c.purchase) };
        }))`, context));
        """
        module = Path(__file__).resolve().parents[1] / "design" / "antive-v2" / "local-budget.js"
        completed = subprocess.run(
            ["node", "-e", runner, str(module)], input=json.dumps(cases),
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout),
                         [{"profile": c["profile"], "check": c["check"]} for c in cases])
