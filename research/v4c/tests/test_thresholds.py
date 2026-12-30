"""Synthetic metadata-only fixtures; no actual Antive training/evaluation data."""
import csv
from hashlib import sha256
import io
import unittest
from research.v4c import thresholds as t


def csv_bytes(rows, fields):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, sorted(fields))
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def fixture():
    plan, replay = [], []
    for fold in range(1, 6):
        for gold, p, accept, reject, orig in (
            ("expense", ("0.15", "0.75", "0.10"), "expense", "clarify", "expense"),
            ("purchase", ("0.10", "0.10", "0.80"), "purchase", "clarify", "purchase"),
            ("clarify", ("0.20", "0.65", "0.15"), "expense", "clarify", "expense"),
        ):
            row = {"id": f"{fold}-{gold}", "family_id": f"family-{fold}",
                   "gold": gold, "source": "human_dev", "fold": str(fold)}
            plan.append(row)
            replay.append({**row, **dict(zip(("p_clarify", "p_expense", "p_purchase"), p)),
                           "http_accept": accept, "http_clarify": reject,
                           "http_original": orig, "e0_http": gold})
    return plan, replay


def validated(plan, replay):
    return t.load_rows(csv_bytes(plan, t.PLAN_FIELDS), csv_bytes(replay, t.REPLAY_FIELDS), enforce_counts=False)


class ThresholdsTests(unittest.TestCase):
    def test_grid_constraint_and_exact_ties(self):
        rows = validated(*fixture())
        baseline, grid, chosen = t.choose(rows)
        self.assertEqual(441, len(grid))
        self.assertEqual(0, baseline["false_expense"])
        self.assertEqual({"expense": .75, "purchase": .8}, chosen["thresholds"])
        self.assertEqual(1, chosen["macro_f1"])
        self.assertEqual(1, chosen["recall"]["expense"])
        self.assertEqual(0, chosen["false_expense"])
        self.assertGreater(chosen["false_expense_ci95_wilson"][1], 0)

    def test_original_threshold_parity_required(self):
        plan, replay = fixture()
        replay[0]["http_original"] = "clarify"
        with self.assertRaisesRegex(ValueError, "Counterfactual"):
            validated(plan, replay)

    def test_bypass_constant(self):
        plan, replay = fixture()
        row = replay[0]
        for label in t.LABELS:
            row["p_"+label] = ""
        row["http_accept"] = row["http_clarify"] = row["http_original"] = "clarify"
        self.assertIsNone(validated(plan, replay)[1]["top"])
        row["http_accept"] = "expense"
        with self.assertRaisesRegex(ValueError, "Bypassed"):
            validated(plan, replay)

    def test_v4_first_argmax_tie_and_boundary(self):
        plan, replay = fixture()
        row = replay[0]
        row.update(p_clarify="0.1", p_expense="0.45", p_purchase="0.45", http_original="clarify")
        rows = validated(plan,replay)
        obj = next(r for r in rows if r["id"] == row["id"])
        self.assertEqual(("expense", .45), obj["top"])
        self.assertEqual("expense", t.route(obj, {"expense": .45, "purchase": .90}))
        self.assertEqual("clarify", t.route(obj, {"expense": .50, "purchase": .0}))
        row.update(p_clarify="0.4", p_expense="0.4", p_purchase="0.2", http_accept="clarify")
        self.assertEqual(("clarify", .4), next(r for r in validated(plan,replay) if r["id"] == row["id"])["top"])

    def test_no_feasible_even_abstain(self):
        plan, replay = fixture()
        for r in replay:
            if r["gold"] == "clarify":
                r["http_clarify"] = "expense"
        _, grid, selected = t.choose(validated(plan,replay))
        self.assertIsNone(selected)
        self.assertFalse(any(r["feasible"] for r in grid))

    def test_csv_no_raw_text(self):
        plan, replay = fixture()
        rows = [{**r, "text": "synthetic test"} for r in replay]
        with self.assertRaisesRegex(ValueError, "metadata-only"):
            t.load_rows(csv_bytes(plan,t.PLAN_FIELDS),
                        csv_bytes(rows,t.REPLAY_FIELDS | {"text"}), enforce_counts=False)

    def test_reject_human_val_and_extra_legacy(self):
        for source in ("human_val", "legacy_train", "owner_locked"):
            plan, replay = fixture()
            plan[0]["source"] = replay[0]["source"] = source
            with self.assertRaisesRegex(ValueError, "held-new"):
                validated(plan,replay)

    def test_family_overlap_and_wrong_gold(self):
        plan, replay = fixture()
        plan[3]["family_id"] = replay[3]["family_id"] = plan[0]["family_id"]
        with self.assertRaisesRegex(ValueError, "family spans"):
            validated(plan,replay)
        plan,replay = fixture()
        replay[0]["gold"] = "purchase"
        with self.assertRaisesRegex(ValueError, "membership"):
            validated(plan,replay)

    def test_missing_member_and_duplicate(self):
        plan, replay = fixture()
        with self.assertRaisesRegex(ValueError,"membership"):
            validated(plan,replay[:-1])
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            validated(plan,[*replay,replay[0]])

    def test_invalid_probs(self):
        for values in (("nan","0.5","0.5"), ("","0.3","0.7"), ("0.5","0.5","0.5"),
                       ("-0.1","0.4","0.7")):
            plan,replay = fixture()
            replay[0].update(zip(("p_clarify","p_expense","p_purchase"),values))
            with self.assertRaises(ValueError):
                validated(plan,replay)

    def test_pair_bootstrap_deterministic(self):
        rows = validated(*fixture())
        result = t.paired_group_bootstrap(rows,{"expense":.75,"purchase":.80},replicates=100)
        self.assertEqual(100,result["valid"])
        self.assertEqual([0.,0.], result["ci95"]["macro_f1"]["delta_e3_minus_e0"])
        self.assertEqual(result,t.paired_group_bootstrap(rows,{"expense":.75,"purchase":.80},replicates=100))

    def test_protocol_provenance_fail_closed(self):
        plan,replay = fixture()
        p,o = csv_bytes(plan,t.PLAN_FIELDS),csv_bytes(replay,t.REPLAY_FIELDS)
        protocol = b"predeclared synthetic protocol"
        provenance = {"schema":1,"stage":"group_oof_http_replay","parent_experiment":"E1",
                      "temperature":1,"protocol_sha256":sha256(protocol).hexdigest(),
                      "fold_plan_sha256":sha256(p).hexdigest(),"predictions_sha256":sha256(o).hexdigest()}
        self.assertEqual(provenance["predictions_sha256"],t.verify_provenance(provenance,protocol,p,o,provenance["protocol_sha256"])["predictions_sha256"])
        with self.assertRaisesRegex(ValueError,"protocol digest"):
            t.verify_provenance(provenance,protocol+b"tampered",p,o,provenance["protocol_sha256"])
        with self.assertRaisesRegex(ValueError,"provenance digest"):
            t.verify_provenance(provenance,protocol,p,o+b"tampered",provenance["protocol_sha256"])
        with self.assertRaisesRegex(ValueError,"fixed-temperature"):
            t.verify_provenance({**provenance,"temperature":0.8},protocol,p,o,provenance["protocol_sha256"])
        with self.assertRaisesRegex(ValueError,"fixed-temperature"):
            t.verify_provenance({**provenance,"parent_experiment":"E0"},protocol,p,o,provenance["protocol_sha256"])

    def test_full_pool_report_synthetic(self):
        basic_plan, basic_replay = fixture()
        plan, replay = [], []
        for index in range(44):
            for p,r in zip(basic_plan,basic_replay,strict=True):
                update = {"id": f"{index}:{p['id']}", "family_id": f"{index}:{p['family_id']}",
                          "source": "human_dev" if index < 4 else "colloquial_train"}
                plan.append({**p,**update})
                replay.append({**r,**update})
        p,o = csv_bytes(plan,t.PLAN_FIELDS),csv_bytes(replay,t.REPLAY_FIELDS)
        protocol = b"synthetic only"
        provenance = {"schema":1,"stage":"group_oof_http_replay","parent_experiment":"E2",
                      "temperature":1,"protocol_sha256":sha256(protocol).hexdigest(),
                      "fold_plan_sha256":sha256(p).hexdigest(),"predictions_sha256":sha256(o).hexdigest()}
        report = t.build_report(provenance,protocol,p,o,provenance["protocol_sha256"])
        self.assertEqual(660,report["n"])
        self.assertEqual(220,report["n_families"])
        self.assertEqual(660,report["original_threshold_http_parity"])
        self.assertEqual({"colloquial_train":600,"human_dev":60},report["source_counts"])
        self.assertEqual("SELECTED_DEVELOPMENT_ONLY",report["status"])
        self.assertEqual({"expense":.75,"purchase":.80},report["selected"]["thresholds"])
        self.assertEqual(5000,report["paired_bootstrap"]["valid"])

    def test_minimum_counts_only_cli_full_input(self):
        plan,replay=fixture()
        with self.assertRaisesRegex(ValueError,"60 human_dev"):
            t.load_rows(csv_bytes(plan,t.PLAN_FIELDS),csv_bytes(replay,t.REPLAY_FIELDS))


if __name__ == "__main__":
    unittest.main()
