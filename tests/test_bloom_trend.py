import csv
import unittest
from pathlib import Path

from tests.test_question_labels import VALID_LEVELS


class BloomEraTrendLabelsTest(unittest.TestCase):
    def _assert_labels_match_questions(self, sample_dir, labels_name):
        root = Path(__file__).resolve().parent.parent
        questions_path = root / "data" / sample_dir / "questions.csv"
        labels_path = root / "results" / labels_name

        with questions_path.open(encoding="utf-8", newline="") as source:
            expected_ids = [row["question_id"] for row in csv.DictReader(source)]

        with labels_path.open(encoding="utf-8", newline="") as source:
            label_rows = list(csv.DictReader(source))

        labeled_ids = [row["question_id"] for row in label_rows]
        self.assertEqual(len(expected_ids), 49)
        self.assertEqual(len(labeled_ids), len(set(labeled_ids)), f"Duplicate ID in {labels_name}.")
        self.assertEqual(set(labeled_ids), set(expected_ids), f"ID mismatch in {labels_name}.")

        for row in label_rows:
            self.assertIn(row["bloom_level"], VALID_LEVELS)
            self.assertTrue(row["acm_verb"].strip())
            self.assertTrue(row["supporting_phrase"].strip())
            self.assertTrue(row["rationale"].strip())

    def test_2021_sample_labels_valid(self):
        self._assert_labels_match_questions("2021-11-01_to_2021-11-07_sample", "question_labels_2021.csv")

    def test_2022_sample_labels_valid(self):
        self._assert_labels_match_questions("2022-11-01_to_2022-11-07_sample", "question_labels_2022.csv")

    def test_2023_sample_labels_valid(self):
        self._assert_labels_match_questions("2023-11-01_to_2023-11-07_sample", "question_labels_2023.csv")

    def test_2024_sample_labels_valid(self):
        self._assert_labels_match_questions("2024-11-01_to_2024-11-07_sample", "question_labels_2024.csv")

    def test_2025_sample_labels_valid(self):
        self._assert_labels_match_questions("2025-11-01_to_2025-11-07_sample", "question_labels_2025.csv")
