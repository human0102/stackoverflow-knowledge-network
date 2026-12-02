# Stack Overflow knowledge network

This solo Learning Analytics project uses a directed network and Bloom’s taxonomy to study Stack Overflow interactions in the `python` tag during the first week of November 2026.

## Project dataset

The sample includes questions tagged `python` and created November 1–7, 2026, inclusive (UTC), plus answers to those questions available at collection time. Python is used in introductory programming courses, which makes the tag relevant to university students. The seven-day window keeps manual review of every question feasible. The sample represents users of the tag. Their student status is unknown.

The API returned 49 questions and 58 answers from 66 identifiable participants. Of the 49 questions, 40 received at least one answer by collection time. After excluding self-answers and interactions with missing user IDs, the snapshot contains 48 distinct directed answerer-to-asker pairs. Three of those pairs interacted on multiple questions.

| File | Contents |
| --- | --- |
| [questions.csv](data/2026-11-01_to_2026-11-07/questions.csv) | One row per question, including unanswered questions, with title, tags, asker ID, and body |
| [answers.csv](data/2026-11-01_to_2026-11-07/answers.csv) | One row per answer, with answerer ID, question ID, and body. Answers can postdate the question window. |
| [metadata.json](data/2026-11-01_to_2026-11-07/metadata.json) | API version, tag, sampling dates, retrieval timestamp, sort order, and row counts |

Join the CSVs on `question_id`. Both files include post URLs, available author attribution, and the per-post content license. Post bodies are stored as HTML. The snapshot can be analyzed offline.

## Collect a fresh snapshot

With Python 3.9 or newer, run this from the repository root. The collector uses the standard library and writes to a new directory. The live API can reflect later answers, edits, and deletions.

```sh
python collect.py --tag python --start 2026-11-01 --end 2026-11-07 --output data/november-rerun
```

[collect.py](collect.py) pages through tagged questions and retrieves their answers in batches. Checks on the November snapshot confirmed unique post IDs, question dates and tags within scope, nonempty bodies, and a matching question for every answer. Use the November files linked above for all project figures and labels. [Questions endpoint](https://api.stackexchange.com/docs/questions) · [Answers endpoint](https://api.stackexchange.com/docs/answers-on-questions)

## Build the node table

Run the following command from the repository root to regenerate [nodes.csv](results/nodes.csv) offline.

```sh
python build_nodes.py data/2026-11-01_to_2026-11-07 results/nodes.csv
```

[build_nodes.py](build_nodes.py) counts each identifiable user's distinct questions and answers, including unanswered questions and self-answers. Their sum determines node activity. Rows are sorted by decreasing activity, with ties broken by ascending numeric user ID. Checking every row against the November source files confirmed 66 nodes and 107 posts (49 questions and 58 answers). User `32863643` has the highest activity, with 11 questions and 12 answers.

## Build the directed edge table

Run these commands from the repository root to regenerate [edges.csv](results/edges.csv) offline and run the [edge table test](tests/test_build_edges.py).

```sh
python build_edges.py data/2026-11-01_to_2026-11-07 results/edges.csv
python -B -m unittest discover -s tests -v
```

[build_edges.py](build_edges.py) joins each answer to its question. An edge points from `answerer_id` to `asker_id`. Its `weight` counts distinct questions answered between that ordered pair. For example, user `25441514` answered questions `80014095` and `80014112` from user `32863643`, giving that edge weight 2.

The November data produces 45 edges with weight 1 and three with weight 2. Seven self-answers were excluded from the edge table. All answers had identifiable endpoints. An independent count from the two source CSVs matched all 48 rows. The test fixture checks repeated answers to one question, reciprocal edges, self-answers, missing users, and an unanswered question.

## Draw the directed network

With Python 3.10 or newer, run these commands from the repository root to regenerate the [network figure](results/network.png).

```sh
python -m pip install -r requirements.txt
python plot_network.py results/nodes.csv results/edges.csv results/network.png
```

The figure shows the 20 most active users from the full 66-user graph, breaking activity ties by ascending numeric user ID. It retains the 14 arrows whose endpoints are both in that group, including all three weight-2 edges. Node area is proportional to posting activity. Arrows point from answerer to asker, and their width is proportional to the distinct questions answered. Five displayed users have no arrows to others in the displayed group and appear along the bottom.

## Compute network measures

Run these commands from the repository root to regenerate [metrics.csv](results/metrics.csv) offline and run the [metrics test](tests/test_compute_metrics.py).

```sh
python compute_metrics.py results/nodes.csv results/edges.csv results/metrics.csv
python -B -m unittest discover -s tests -v
```

[compute_metrics.py](compute_metrics.py) computes all four measures on the full 66-user, 48-edge directed graph and marks the 20 users shown in [network.png](results/network.png) with `displayed=true`. In-degree and out-degree centrality divide each user's distinct answerers or askers by 65 (`N - 1`). HITS uses the distinct-question edge weights with L1-normalized hub and authority scores.

On the November snapshot, user `32863643` has the highest in-degree centrality (`0.169231`, 11 answerers), out-degree centrality (`0.076923`, 5 askers), and authority score (`0.673104`), yet a hub score of `0.000000` because none of the five askers it answered received answers from the dominant hub cluster. Users `9407941` and `25441514` tie for the highest hub score (`0.143156`) because each answered two distinct questions from `32863643`.

## Label questions by Bloom’s taxonomy

[question_labels.csv](results/question_labels.csv) assigns each of the 49 questions in [questions.csv](data/2026-11-01_to_2026-11-07/questions.csv) one level from the [ACM CCECC Bloom’s for Computing](https://ccecc.acm.org/assessment/blooms-for-computing) verb table (`Remembering`, `Understanding`, `Applying`, `Analyzing`, `Evaluating`, or `Creating`), along with the matched verb, supporting phrase from the question text, and decision rationale (including ambiguous cases).

| Bloom’s level | Questions (out of 49) |
| --- | --- |
| Remembering | 1 |
| Understanding | 3 |
| Applying | 16 |
| Analyzing | 18 |
| Evaluating | 6 |
| Creating | 5 |

Run `python -B -m unittest discover -s tests -v` to verify with [test_question_labels.py](tests/test_question_labels.py) that every `question_id` appears exactly once with a valid level, verb, supporting phrase, and rationale.

## Build and draw the Bloom’s network

Run these commands from the repository root to regenerate [bloom_edges.csv](results/bloom_edges.csv), render [bloom_network.png](results/bloom_network.png), and run the [Bloom edge tests](tests/test_build_bloom_edges.py).

```sh
python build_bloom_edges.py data/2026-11-01_to_2026-11-07 results/question_labels.csv results/bloom_edges.csv
python plot_bloom_network.py results/nodes.csv results/edges.csv results/bloom_edges.csv results/bloom_network.png
python -B -m unittest discover -s tests -v
```

[build_bloom_edges.py](build_bloom_edges.py) joins each answer to its question’s Bloom’s level by `question_id` and counts distinct questions per `(answerer_id, asker_id, bloom_level)` triple, applying the same exclusions as [build_edges.py](build_edges.py). Across the full graph, the 48 ordered pairs split into 51 Bloom-level edges (every pair’s level weights sum to its aggregate weight in [edges.csv](results/edges.csv)). All three weight-2 pairs split across two distinct levels: `9407941 → 32863643` (`Understanding` + `Applying`), `25441514 → 32863643` (`Applying` + `Analyzing`), and `32863643 → 33281577` (`Applying` + `Creating`).

| Bloom’s level | Questions (49) | Full-graph edges (51) | Top-20 edges (17) |
| --- | ---: | ---: | ---: |
| Remembering | 1 | 0 | 0 |
| Understanding | 3 | 3 | 2 |
| Applying | 16 | 16 | 4 |
| Analyzing | 18 | 19 | 5 |
| Evaluating | 6 | 7 | 3 |
| Creating | 5 | 6 | 3 |

[plot_bloom_network.py](plot_bloom_network.py) displays one panel per Bloom’s level using the same 20 users, node positions, node-area convention, and edge-width scale as [network.png](results/network.png). Question counts differ from interaction counts because a question can receive zero interpersonal answers (as with the single `Remembering` question) or answers from multiple users.

## Compare Bloom’s levels across 2021–2026

To contextualize the November 2026 `python` sample, [collect_era_samples.py](collect_era_samples.py) collects matched November 1–7 samples from 2021 through 2025 by taking the first 7 `python` questions created on each UTC day (`n = 49` per year, matching all 49 questions in November 2026; `n = 294` total). Surviving weekly `python` question counts dropped from `4,393` (Nov 2021) and `4,396` (Nov 2022) to `1,520` (Nov 2023), `601` (Nov 2024), `149` (Nov 2025), and `49` (Nov 2026). All historical samples were labeled with the same ACM CCECC Bloom’s rubric in [question_labels_2021.csv](results/question_labels_2021.csv) through [question_labels_2025.csv](results/question_labels_2025.csv).

Run these commands from the repository root to regenerate [bloom_era_trend.png](results/bloom_era_trend.png) offline and validate all six label tables with [test_bloom_trend.py](tests/test_bloom_trend.py).

```sh
python plot_bloom_trend.py results/bloom_era_trend.png
python -B -m unittest discover -s tests -v
```

| Bloom’s level | Nov 2021 | Nov 2022 | Nov 2023 | Nov 2024 | Nov 2025 | Nov 2026 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Remembering | 2 (4.1%) | 1 (2.0%) | 1 (2.0%) | 0 (0.0%) | 0 (0.0%) | 1 (2.0%) |
| Understanding | 2 (4.1%) | 3 (6.1%) | 3 (6.1%) | 2 (4.1%) | 3 (6.1%) | 3 (6.1%) |
| Applying | 23 (46.9%) | 27 (55.1%) | 23 (46.9%) | 17 (34.7%) | 11 (22.4%) | 16 (32.7%) |
| Analyzing | 18 (36.7%) | 16 (32.7%) | 17 (34.7%) | 22 (44.9%) | 20 (40.8%) | 18 (36.7%) |
| Evaluating | 3 (6.1%) | 1 (2.0%) | 3 (6.1%) | 5 (10.2%) | 10 (20.4%) | 6 (12.2%) |
| Creating | 1 (2.0%) | 1 (2.0%) | 2 (4.1%) | 3 (6.1%) | 5 (10.2%) | 5 (10.2%) |

Across the six November 1–7 cohorts, routine `Applying` questions averaged 51.0% before ChatGPT (`2021–2022`) before dropping to 22.4%–34.7% in `2024–2026`, `Analyzing` remained the steady core (32.7%–44.9%), and combined `Evaluating + Creating` rose from 4.1%–8.2% (`2021–2022`) to 16.3%–30.6% (`2024–2026`). Weekly totals reflect non-deleted questions returned by the Stack Exchange API at collection time.
