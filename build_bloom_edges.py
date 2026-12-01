"""Build Bloom-labeled answerer-to-asker edges from a saved Stack Overflow sample."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path


BLOOM_LEVELS = (
    "Remembering",
    "Understanding",
    "Applying",
    "Analyzing",
    "Evaluating",
    "Creating",
)
LEVEL_ORDER = {level: index for index, level in enumerate(BLOOM_LEVELS)}


def build_bloom_edges(sample, labels_path, output):
    with (sample / "questions.csv").open(encoding="utf-8", newline="") as source:
        askers = {row["question_id"]: row["user_id"] for row in csv.DictReader(source)}

    with labels_path.open(encoding="utf-8", newline="") as source:
        labels = {}
        for row in csv.DictReader(source):
            level = row["bloom_level"]
            if level not in LEVEL_ORDER:
                raise ValueError(f"Unknown Bloom level {level!r} for question {row['question_id']}.")
            labels[row["question_id"]] = level

    missing_labels = sorted(set(askers) - set(labels))
    if missing_labels:
        raise ValueError(f"Missing Bloom labels for question IDs: {', '.join(missing_labels[:5])}")

    questions_by_triple = defaultdict(set)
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
                questions_by_triple[int(answerer), int(asker), labels[question]].add(question)

    rows = sorted(
        questions_by_triple.items(),
        key=lambda item: (item[0][0], item[0][1], LEVEL_ORDER[item[0][2]]),
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(["answerer_id", "asker_id", "bloom_level", "weight"])
        for (answerer, asker, level), questions in rows:
            writer.writerow([answerer, asker, level, len(questions)])

    print(
        f"{len(rows)} Bloom edges across {len({(a, b) for (a, b, _) in questions_by_triple})} pairs; "
        f"excluded {self_answers} self-answers and {missing_users} answers missing a user ID."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path, help="Directory containing questions.csv and answers.csv")
    parser.add_argument("labels", type=Path, help="CSV mapping question_id to bloom_level")
    parser.add_argument("output", type=Path, help="Destination CSV for Bloom-split edges")
    args = parser.parse_args()
    build_bloom_edges(args.sample, args.labels, args.output)
