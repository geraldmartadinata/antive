"""Static V4c fitting contracts; tests do not fit a model or read human files."""
import unittest
from research.v4c.src import train


class GroupPlanTest(unittest.TestCase):
    def rows(self):
        return [
            dict(
                id=f"{group}-{label}", family_id=f"family-{group}", gold=label,
                source="test", cohort="test", text=f"synthetic {group} {label}",
                sample_weight=1.0,
            )
            for group in range(10)
            for label in train.LABELS
        ]

    def test_folds_are_deterministic_unique_and_group_disjoint(self):
        rows = self.rows()
        assignment = train.planned_rows(rows)
        self.assertEqual(assignment, train.planned_rows(rows))
        self.assertEqual(len(assignment), len(rows))
        self.assertEqual({r["fold"] for r in assignment}, set(range(1, 6)))
        for group in {row["family_id"] for row in rows}:
            self.assertEqual(len({r["fold"] for r in assignment if r["family_id"] == group}), 1)
        self.assertEqual(
            train.rows_csv(assignment, train.PLAN_FIELDS).splitlines()[0],
            b"id,family_id,gold,source,fold",
        )

    def test_legacy_rows_remain_fixed_in_every_fold(self):
        new = self.rows()
        legacy = [dict(new[0], id="old", family_id="legacy:one", cohort="legacy")]
        assignment = train.planned_rows(legacy + new)
        self.assertEqual(assignment[0]["fold"], 0)
        self.assertEqual(len([r for r in assignment if r["fold"] > 0]), len(new))
        for fold in range(1, 6):
            self.assertIn(assignment[0], [r for r in assignment if r["fold"] != fold])

    def test_reject_validation_and_combined_inputs_before_file_read(self):
        for path in ("research/v4c/data/human_val.csv", "research/v4c/data/kalimat-manusia-120.csv"):
            with self.assertRaisesRegex(ValueError, "allow-list"):
                train.checked_csv(path, "0" * 64)

    def test_original_configuration_fixed(self):
        self.assertEqual(train.SCALES, (.7, .95, 1.3, 1.05, 1.15))
        self.assertEqual(train.C, 2)
        self.assertEqual(train.THRESHOLDS, {"expense": .55, "purchase": .70})


if __name__ == "__main__":
    unittest.main()
