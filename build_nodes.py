"""Build the user activity table for a saved Stack Overflow sample."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path


def count_posts(path, id_field):
    posts = defaultdict(set)
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            if row["user_id"]:
                posts[int(row["user_id"])].add(row[id_field])
    return {user: len(ids) for user, ids in posts.items()}


def build_nodes(sample, output):
    questions = count_posts(sample / "questions.csv", "question_id")
    answers = count_posts(sample / "answers.csv", "answer_id")
    nodes = []
    for user in questions.keys() | answers.keys():
        asked = questions.get(user, 0)
        answered = answers.get(user, 0)
        nodes.append((user, asked, answered, asked + answered))
    nodes.sort(key=lambda row: (-row[3], row[0]))

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(["user_id", "questions_asked", "answers_posted", "activity"])
        writer.writerows(nodes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path, help="Directory containing questions.csv and answers.csv")
    parser.add_argument("output", type=Path, help="Destination CSV for the node table")
    args = parser.parse_args()
    build_nodes(args.sample, args.output)
