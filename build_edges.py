"""Build weighted answerer-to-asker edges from a saved Stack Overflow sample."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path


def build_edges(sample, output):
    with (sample / "questions.csv").open(encoding="utf-8", newline="") as source:
        askers = {row["question_id"]: row["user_id"] for row in csv.DictReader(source)}

    questions_by_pair = defaultdict(set)
    missing_users = 0
    self_answers = 0
    with (sample / "answers.csv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            question = row["question_id"]
            asker = askers[question]
            answerer = row["user_id"]
            if not asker or not answerer:
                missing_users += 1
            elif asker == answerer:
                self_answers += 1
            else:
                questions_by_pair[int(answerer), int(asker)].add(question)

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(["answerer_id", "asker_id", "weight"])
        for (answerer, asker), questions in sorted(questions_by_pair.items()):
            writer.writerow([answerer, asker, len(questions)])

    print(f"{len(questions_by_pair)} edges; excluded {self_answers} self-answers "
          f"and {missing_users} answers missing a user ID.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path, help="Directory containing questions.csv and answers.csv")
    parser.add_argument("output", type=Path, help="Destination CSV for the edge table")
    args = parser.parse_args()
    build_edges(args.sample, args.output)
