import csv
import unittest
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from build_bloom_edges import build_bloom_edges
from build_edges import build_edges
from build_nodes import build_nodes


class BloomEdgesTest(unittest.TestCase):
    def test_hand_checkable_fixture_and_repeated_answer(self):
        # A (1) answers three of B's (2) questions: two Applying, one Analyzing.
        # Adding another answer by A to one of those questions increases A's activity
        # by 1 while keeping aggregate weight = 3 and level weights = 2 and 1.
        with TemporaryDirectory() as directory:
            sample = Path(directory)
            (sample / "questions.csv").write_text(
                "question_id,user_id\n"
                "101,2\n"
                "102,2\n"
                "103,2\n"
                "104,3\n",  # Unanswered question: adds 1 activity for user 3, 0 edges.
                encoding="utf-8",
            )
            labels = sample / "labels.csv"
            labels.write_text(
                "question_id,bloom_level\n"
                "101,Applying\n"
                "102,Applying\n"
                "103,Analyzing\n"
                "104,Evaluating\n",
                encoding="utf-8",
            )

            base_answers = (
                "answer_id,question_id,user_id\n"
                "201,101,1\n"
                "202,102,1\n"
                "203,103,1\n"
            )
            (sample / "answers.csv").write_text(base_answers, encoding="utf-8")

            nodes_out = sample / "nodes.csv"
            edges_out = sample / "edges.csv"
            bloom_out = sample / "bloom_edges.csv"

            build_nodes(sample, nodes_out)
            build_edges(sample, edges_out)
            build_bloom_edges(sample, labels, bloom_out)

            with nodes_out.open(encoding="utf-8", newline="") as source:
                activity_before = {row["user_id"]: int(row["activity"]) for row in csv.DictReader(source)}
            self.assertEqual(activity_before, {"1": 3, "2": 3, "3": 1})

            with edges_out.open(encoding="utf-8", newline="") as source:
                edges_before = list(csv.DictReader(source))
            self.assertEqual(edges_before, [{"answerer_id": "1", "asker_id": "2", "weight": "3"}])

            with bloom_out.open(encoding="utf-8", newline="") as source:
                bloom_before = list(csv.DictReader(source))
            self.assertEqual(bloom_before, [
                {"answerer_id": "1", "asker_id": "2", "bloom_level": "Applying", "weight": "2"},
                {"answerer_id": "1", "asker_id": "2", "bloom_level": "Analyzing", "weight": "1"},
            ])

            # Add another answer by A (1) to question 101.
            (sample / "answers.csv").write_text(base_answers + "204,101,1\n", encoding="utf-8")

            build_nodes(sample, nodes_out)
            build_edges(sample, edges_out)
            build_bloom_edges(sample, labels, bloom_out)

            with nodes_out.open(encoding="utf-8", newline="") as source:
                activity_after = {row["user_id"]: int(row["activity"]) for row in csv.DictReader(source)}
            self.assertEqual(activity_after["1"], activity_before["1"] + 1)
            self.assertEqual(activity_after["2"], activity_before["2"])
            self.assertEqual(activity_after["3"], 1)

            with edges_out.open(encoding="utf-8", newline="") as source:
                self.assertEqual(list(csv.DictReader(source)), edges_before)
            with bloom_out.open(encoding="utf-8", newline="") as source:
                self.assertEqual(list(csv.DictReader(source)), bloom_before)

    def test_november_bloom_weights_sum_to_aggregate_weights(self):
        root = Path(__file__).resolve().parent.parent
        edges_path = root / "results" / "edges.csv"
        bloom_path = root / "results" / "bloom_edges.csv"

        with edges_path.open(encoding="utf-8", newline="") as source:
            aggregate = {
                (int(row["answerer_id"]), int(row["asker_id"])): int(row["weight"])
                for row in csv.DictReader(source)
            }

        summed = defaultdict(int)
        with bloom_path.open(encoding="utf-8", newline="") as source:
            for row in csv.DictReader(source):
                summed[int(row["answerer_id"]), int(row["asker_id"])] += int(row["weight"])

        self.assertEqual(len(aggregate), 48)
        self.assertEqual(dict(summed), aggregate)
