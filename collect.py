"""Collect one tagged cohort of Stack Overflow questions and their answers."""

import argparse
import csv
from datetime import date, datetime, time, timedelta, timezone
import gzip
import html
import json
from pathlib import Path
from shutil import rmtree
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4


API = "https://api.stackexchange.com/2.3"
COMMON_FIELDS = ["user_id", "author", "author_url", "created_utc", "url", "content_license", "body_html"]


def fetch_pages(route, **filters):
    params = dict(site="stackoverflow", filter="withbody", sort="creation",
                  order="asc", pagesize=100, page=1, **filters)
    while True:
        request = Request(f"{API}/{route}?{urlencode(params)}",
                          headers={"Accept-Encoding": "gzip", "User-Agent": "learning-analytics-project/1.0"})
        with urlopen(request, timeout=45) as response:
            raw = response.read()
        if raw.startswith(b"\x1f\x8b"):
            raw = gzip.decompress(raw)
        page = json.loads(raw)
        if "error_message" in page:
            raise ValueError(page["error_message"])
        if page.get("backoff"):
            sleep(page["backoff"])
        yield from page["items"]
        if not page["has_more"]:
            return
        if page.get("quota_remaining") == 0:
            raise ValueError("API quota exhausted during pagination")
        params["page"] += 1


def post_fields(post, url):
    owner = post.get("owner") or {}
    return dict(user_id=owner.get("user_id"), author=html.unescape(owner.get("display_name", "")),
                author_url=owner.get("link"), created_utc=datetime.fromtimestamp(
                    post["creation_date"], timezone.utc).isoformat(),
                url=url, content_license=post.get("content_license"), body_html=post["body"])


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def collect(tag, start, end, output):
    if output.exists():
        raise ValueError(f"{output} already exists. Choose a new output directory.")
    start_utc = datetime.combine(start, time.min, timezone.utc)
    stop_utc = datetime.combine(end + timedelta(days=1), time.min, timezone.utc)
    questions = {}
    for post in fetch_pages("questions", tagged=tag, fromdate=int(start_utc.timestamp()),
                            todate=int(stop_utc.timestamp()) - 1):
        qid = post["question_id"]
        questions[qid] = dict(question_id=qid, title=html.unescape(post["title"]),
                              tags="|".join(post["tags"]), **post_fields(post, post["link"]))

    answers = {}
    ids = sorted(questions)
    for offset in range(0, len(ids), 100):
        batch = ";".join(str(qid) for qid in ids[offset:offset + 100])
        for post in fetch_pages(f"questions/{batch}/answers"):
            aid = post["answer_id"]
            answers[aid] = dict(answer_id=aid, question_id=post["question_id"],
                                **post_fields(post, f"https://stackoverflow.com/a/{aid}"))

    metadata = dict(site="stackoverflow", api=API, tag=tag, question_start_utc=str(start),
                    question_end_utc_inclusive=str(end), sort="creation", order="asc",
                    answer_window="All available answers to the selected questions at collection time",
                    collected_utc=datetime.now(timezone.utc).isoformat(),
                    questions=len(questions), answers=len(answers))
    output.parent.mkdir(parents=True, exist_ok=True)
    snapshot = output.parent / f".{output.name}-{uuid4().hex}"
    snapshot.mkdir()
    try:
        write_csv(snapshot / "questions.csv", ["question_id", "title", "tags", *COMMON_FIELDS],
                  (questions[qid] for qid in ids))
        write_csv(snapshot / "answers.csv", ["answer_id", "question_id", *COMMON_FIELDS],
                  (answers[aid] for aid in sorted(answers)))
        (snapshot / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        snapshot.rename(output)
    finally:
        if snapshot.exists():
            rmtree(snapshot)
    print(f"{output}: {len(questions)} questions, {len(answers)} answers")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--start", type=date.fromisoformat, required=True, help="First question date (UTC)")
    parser.add_argument("--end", type=date.fromisoformat, required=True, help="Last question date (UTC, inclusive)")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.start > args.end:
        parser.error("--end must be on or after --start")
    try:
        collect(args.tag, args.start, args.end, args.output)
    except (HTTPError, URLError, OSError, ValueError) as error:
        parser.exit(1, f"Collection failed: {error}\n")
