"""Collect matched daily samples of Stack Overflow questions for historical comparison."""

import argparse
import csv
from datetime import date, datetime, time, timedelta, timezone
import gzip
import html
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API = "https://api.stackexchange.com/2.3"
FIELDS = [
    "question_id",
    "title",
    "tags",
    "user_id",
    "author",
    "author_url",
    "created_utc",
    "url",
    "content_license",
    "body_html",
]


def api_get(route, **params):
    query = dict(site="stackoverflow", **params)
    request = Request(
        f"{API}/{route}?{urlencode(query)}",
        headers={"Accept-Encoding": "gzip", "User-Agent": "learning-analytics-project/1.0"},
    )
    with urlopen(request, timeout=45) as response:
        raw = response.read()
    if raw.startswith(b"\x1f\x8b"):
        raw = gzip.decompress(raw)
    payload = json.loads(raw)
    if "error_message" in payload:
        raise ValueError(payload["error_message"])
    if payload.get("backoff"):
        sleep(payload["backoff"])
    return payload


def collect_daily_sample(tag, year, per_day, output_dir):
    start = date(year, 11, 1)
    end = date(year, 11, 7)

    # Fetch total surviving questions in the full Nov 1-7 window for context.
    week_start = int(datetime.combine(start, time.min, timezone.utc).timestamp())
    week_stop = int(datetime.combine(end + timedelta(days=1), time.min, timezone.utc).timestamp()) - 1
    total_payload = api_get(
        "questions",
        tagged=tag,
        fromdate=week_start,
        todate=week_stop,
        filter="total",
    )
    weekly_total = total_payload.get("total")

    rows = []
    seen = set()
    for day_offset in range(7):
        day = start + timedelta(days=day_offset)
        day_start = int(datetime.combine(day, time.min, timezone.utc).timestamp())
        day_stop = int(datetime.combine(day + timedelta(days=1), time.min, timezone.utc).timestamp()) - 1
        payload = api_get(
            "questions",
            tagged=tag,
            fromdate=day_start,
            todate=day_stop,
            filter="withbody",
            sort="creation",
            order="asc",
            pagesize=per_day,
            page=1,
        )
        for post in payload["items"]:
            qid = post["question_id"]
            if qid in seen:
                continue
            seen.add(qid)
            owner = post.get("owner") or {}
            rows.append({
                "question_id": qid,
                "title": html.unescape(post["title"]),
                "tags": "|".join(post["tags"]),
                "user_id": owner.get("user_id", ""),
                "author": html.unescape(owner.get("display_name", "")),
                "author_url": owner.get("link", ""),
                "created_utc": datetime.fromtimestamp(post["creation_date"], timezone.utc).isoformat(),
                "url": post["link"],
                "content_license": post.get("content_license", ""),
                "body_html": post["body"],
            })
        sleep(0.2)

    rows.sort(key=lambda r: r["question_id"])
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "questions.csv").open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "site": "stackoverflow",
        "api": API,
        "tag": tag,
        "question_start_utc": str(start),
        "question_end_utc_inclusive": str(end),
        "sampling_rule": f"First {per_day} questions per UTC day (sort=creation, order=asc) across Nov 1-7",
        "weekly_total_surviving": weekly_total,
        "collected_utc": datetime.now(timezone.utc).isoformat(),
        "questions_sampled": len(rows),
    }
    (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"{year}: sampled {len(rows)} questions (out of {weekly_total} surviving in Nov 1-7) -> {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="python")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--per-day", type=int, default=7)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    collect_daily_sample(args.tag, args.year, args.per_day, args.output)
