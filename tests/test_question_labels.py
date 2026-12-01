import csv
import unittest
from pathlib import Path


VALID_LEVELS = {
    "Remembering",
    "Understanding",
    "Applying",
    "Analyzing",
    "Evaluating",
    "Creating",
}


class QuestionLabelsTest(unittest.TestCase):
    def test_every_question_labeled_once_with_valid_bloom_level(self):
        root = Path(__file__).resolve().parent.parent
        questions_path = root / "data" / "2026-11-01_to_2026-11-07" / "questions.csv"
        labels_path = root / "results" / "question_labels.csv"

        with questions_path.open(encoding="utf-8", newline="") as source:
            expected_ids = [row["question_id"] for row in csv.DictReader(source)]

        with labels_path.open(encoding="utf-8", newline="") as source:
            label_rows = list(csv.DictReader(source))

        labeled_ids = [row["question_id"] for row in label_rows]
        self.assertEqual(len(labeled_ids), len(set(labeled_ids)), "Duplicate question_id found.")
        self.assertEqual(set(labeled_ids), set(expected_ids), "Labeled IDs do not match questions.csv.")

        for row in label_rows:
            self.assertIn(row["bloom_level"], VALID_LEVELS, f"Invalid level for {row['question_id']}.")
            self.assertTrue(row["acm_verb"].strip(), f"Missing acm_verb for {row['question_id']}.")
            self.assertTrue(row["supporting_phrase"].strip(), f"Missing supporting_phrase for {row['question_id']}.")
            self.assertTrue(row["rationale"].strip(), f"Missing rationale for {row['question_id']}.")
