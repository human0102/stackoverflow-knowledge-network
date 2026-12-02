import csv
import unittest
from pathlib import Path

from tests.test_question_labels import VALID_LEVELS


class BloomEraTrendLabelsTest(unittest.TestCase):
    def _assert_labels_match_questions(self, sample_dir, labels_name, expected_count):
        root = Path(__file__).resolve().parent.parent
        questions_path = root / "data" / sample_dir / "questions.csv"
        labels_path = root / "results" / labels_name

        with questions_path.open(encoding="utf-8", newline="") as source:
            expected_ids = [row["question_id"] for row in csv.DictReader(source)]

        with labels_path.open(encoding="utf-8", newline="") as source:
            label_rows = list(csv.DictReader(source))

        labeled_ids = [row["question_id"] for row in label_rows]
        self.assertEqual(len(expected_ids), expected_count)
        self.assertEqual(len(labeled_ids), len(set(labeled_ids)), f"Duplicate ID in {labels_name}.")
        self.assertEqual(set(labeled_ids), set(expected_ids), f"ID mismatch in {labels_name}.")

        for row in label_rows:
            self.assertIn(row["bloom_level"], VALID_LEVELS)
            self.assertTrue(row["acm_verb"].strip())
            self.assertTrue(row["supporting_phrase"].strip())
            self.assertTrue(row["rationale"].strip())

    def test_nov1_7_samples_valid(self):
        for year in (2021, 2022, 2023, 2024, 2025):
            self._assert_labels_match_questions(
                f"{year}-11-01_to_{year}-11-07_sample",
                f"question_labels_{year}.csv",
                49,
            )

    def test_full_november_samples_valid(self):
        expected = {2021: 150, 2022: 150, 2023: 150, 2024: 150, 2025: 149, 2026: 152}
        for year, count in expected.items():
            self._assert_labels_match_questions(
                f"{year}-11_sample",
                f"question_labels_{year}_nov.csv",
                count,
            )

    def test_core_nov1_7_2026_labels_preserved_in_full_nov_2026(self):
        root = Path(__file__).resolve().parent.parent
        with (root / "results" / "question_labels.csv").open(encoding="utf-8", newline="") as f:
            core = {r["question_id"]: r["bloom_level"] for r in csv.DictReader(f)}
        with (root / "results" / "question_labels_2026_nov.csv").open(encoding="utf-8", newline="") as f:
            full = {r["question_id"]: r["bloom_level"] for r in csv.DictReader(f)}
        for qid, level in core.items():
            self.assertEqual(full.get(qid), level)
