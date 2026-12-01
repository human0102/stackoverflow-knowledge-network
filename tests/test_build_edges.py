import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from build_edges import build_edges


class EdgeTableTest(unittest.TestCase):
    def test_direction_distinct_questions_and_exclusions(self):
        with TemporaryDirectory() as directory:
            sample = Path(directory)
            (sample / "questions.csv").write_text(
                "question_id,user_id\n101,2\n102,2\n103,1\n104,\n105,3\n",
                encoding="utf-8",
            )
            (sample / "answers.csv").write_text(
                "answer_id,question_id,user_id\n"
                "201,101,1\n202,101,1\n203,102,1\n"  # Two distinct questions from user 2.
                "204,103,2\n"                        # Reverse direction.
                "205,101,2\n206,104,1\n207,102,\n",  # Self-answer and missing IDs.
                encoding="utf-8",
            )
            output = sample / "edges.csv"
            build_edges(sample, output)
            with output.open(encoding="utf-8", newline="") as result:
                self.assertEqual(list(csv.DictReader(result)), [
                    {"answerer_id": "1", "asker_id": "2", "weight": "2"},
                    {"answerer_id": "2", "asker_id": "1", "weight": "1"},
                ])
