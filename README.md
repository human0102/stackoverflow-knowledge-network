# Stack Overflow knowledge network

This solo Learning Analytics project uses a directed network and Bloom’s taxonomy to study Stack Overflow interactions in the `python` tag during the first week of November 2026, extended with a six-year (`2021–2026`, `n = 901`) longitudinal cognitive-shift analysis and a supervised Bloom’s text classifier benchmark.

- **Final PDF report:** [docs/report.pdf](docs/report.pdf) ([HTML source](docs/report.html))
- **Verification & test evidence:** [docs/verification.md](docs/verification.md) (`16/16` unit tests passing offline)
- **AI usage disclosure:** [AI-Usage.md](AI-Usage.md)

## Quick start (offline reproduction & tests)

After installing the dependencies, run the analysis and tests offline from the repository root. The verified environment uses Python 3.12 and the versions in [requirements.txt](requirements.txt). The scripts read the saved snapshots and manual labels. They regenerate the numerical results and figures used in the report.

```sh
python -m pip install -r requirements.txt

python build_nodes.py data/2026-11-01_to_2026-11-07 results/nodes.csv
python build_edges.py data/2026-11-01_to_2026-11-07 results/edges.csv
python plot_network.py results/nodes.csv results/edges.csv results/network.png
python compute_metrics.py results/nodes.csv results/edges.csv results/metrics.csv
python build_bloom_edges.py data/2026-11-01_to_2026-11-07 results/question_labels.csv results/bloom_edges.csv
python plot_bloom_network.py results/nodes.csv results/edges.csv results/bloom_edges.csv results/bloom_network.png
python plot_bloom_trend.py results/bloom_era_trend.png
python train_bloom_classifier.py

python -B -m unittest discover -s tests -v
```

## Planned features & repository map

All planned core features and extensions are **complete** and verified offline.

| Planned feature | Code | Saved data / outputs | Tests | Status |
| --- | --- | --- | --- | --- |
| 1. Reproducible API data collection | [collect.py](collect.py) | [data/2026-11-01_to_2026-11-07/](data/2026-11-01_to_2026-11-07/) (`questions.csv`, `answers.csv`, `metadata.json`) | Snapshot checks below and [label coverage](tests/test_question_labels.py) | Complete |
| 2. User activity node table | [build_nodes.py](build_nodes.py) | [results/nodes.csv](results/nodes.csv) (`66` users, `107` posts) | [test_build_bloom_edges.py](tests/test_build_bloom_edges.py) | Complete |
| 3. Directed answerer-to-asker edges | [build_edges.py](build_edges.py) | [results/edges.csv](results/edges.csv) (`48` pairs, `7` self-answers excl.) | [test_build_edges.py](tests/test_build_edges.py) | Complete |
| 4. Original network visualization | [plot_network.py](plot_network.py) | [results/network.png](results/network.png), [results/network_explained.png](results/network_explained.png) | Visual inspection | Complete |
| 5. Centrality & weighted HITS metrics | [compute_metrics.py](compute_metrics.py) | [results/metrics.csv](results/metrics.csv) (all `66` users; top `20` flagged) | [test_compute_metrics.py](tests/test_compute_metrics.py) | Complete |
| 6. Manual Bloom’s taxonomy labeling | ACM CCECC rubric | [results/question_labels.csv](results/question_labels.csv) (`49` core questions) | [test_question_labels.py](tests/test_question_labels.py) & [docs/verification.md](docs/verification.md) | Complete |
| 7. Bloom-split edges & 6-panel network | [build_bloom_edges.py](build_bloom_edges.py), [plot_bloom_network.py](plot_bloom_network.py) | [results/bloom_edges.csv](results/bloom_edges.csv) (`51` edges), [results/bloom_network.png](results/bloom_network.png) | [test_build_bloom_edges.py](tests/test_build_bloom_edges.py) | Complete |
| 8. Extension: 2021–2026 Bloom’s shift | [collect_era_samples.py](collect_era_samples.py), [plot_bloom_trend.py](plot_bloom_trend.py) | `data/2021-11_sample/`–`2026-11_sample/`, `results/question_labels_*_nov.csv`, [results/bloom_era_trend.png](results/bloom_era_trend.png) | [test_bloom_trend.py](tests/test_bloom_trend.py) | Complete |
| 9. Extension: Bloom’s text classifier | [train_bloom_classifier.py](train_bloom_classifier.py) | `results/classifier_*.{csv,json}`, [results/bloom_classifier_eval.png](results/bloom_classifier_eval.png) | [test_bloom_classifier.py](tests/test_bloom_classifier.py) | Complete |
| 10. Verification evidence & final report | — | [docs/verification.md](docs/verification.md), [docs/report.pdf](docs/report.pdf), [AI-Usage.md](AI-Usage.md) | `16/16` unit tests passing | Complete |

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

Using the same Python environment as the quick start, run these commands from the repository root to regenerate the [network figure](results/network.png).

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

User `32863643` has the highest in-degree centrality (`0.169231`, 11 answerers), out-degree centrality (`0.076923`, 5 askers) and authority score (`0.673104`). Their hub score rounds to `0.000000` because the five people they answered all have near-zero authority scores. Users `9407941` and `25441514` tie for the highest hub score (`0.143156`). Each answered two distinct questions from `32863643`. The two HITS scores describe different roles in the network. Neither measures technical expertise.

## Label questions by Bloom’s taxonomy

[question_labels.csv](results/question_labels.csv) assigns each of the 49 questions in [questions.csv](data/2026-11-01_to_2026-11-07/questions.csv) one level from the [ACM CCECC Bloom’s for Computing](https://ccecc.acm.org/assessment/blooms-for-computing) verb table (`Remembering`, `Understanding`, `Applying`, `Analyzing`, `Evaluating`, or `Creating`), along with the matched verb, supporting text (sometimes shortened), and decision rationale (including ambiguous cases).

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

[collect_era_samples.py](collect_era_samples.py) collected the first five available `python` questions per UTC day in November 2021–2025 (150 per year through 2024 and 149 in 2025) and all 152 available questions in November 2026. These 901 questions include all 49 core questions with the same Bloom’s levels. Surviving full-November `python` question counts dropped 99.2% from `19,865` (Nov 2021) and `18,628` (Nov 2022) to `6,648` (Nov 2023), `2,498` (Nov 2024), `624` (Nov 2025), and `152` (Nov 2026). All six cohorts were labeled with the same ACM CCECC Bloom’s rubric in [question_labels_2021_nov.csv](results/question_labels_2021_nov.csv) through [question_labels_2026_nov.csv](results/question_labels_2026_nov.csv).

Run these commands from the repository root to regenerate [bloom_era_trend.png](results/bloom_era_trend.png) offline and validate all label tables with [test_bloom_trend.py](tests/test_bloom_trend.py).

```sh
python plot_bloom_trend.py results/bloom_era_trend.png
python -B -m unittest discover -s tests -v
```

| Bloom’s level | Nov 2021 (`n=150`) | Nov 2022 (`n=150`) | Nov 2023 (`n=150`) | Nov 2024 (`n=150`) | Nov 2025 (`n=149`) | Nov 2026 (`n=152`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Remembering | 7 (4.7%) | 2 (1.3%) | 1 (0.7%) | 5 (3.3%) | 5 (3.4%) | 4 (2.6%) |
| Understanding | 3 (2.0%) | 4 (2.7%) | 8 (5.3%) | 2 (1.3%) | 10 (6.7%) | 10 (6.6%) |
| Applying | 60 (40.0%) | 69 (46.0%) | 51 (34.0%) | 44 (29.3%) | 32 (21.5%) | 44 (28.9%) |
| Analyzing | 67 (44.7%) | 65 (43.3%) | 76 (50.7%) | 79 (52.7%) | 73 (49.0%) | 73 (48.0%) |
| Evaluating | 7 (4.7%) | 7 (4.7%) | 8 (5.3%) | 15 (10.0%) | 21 (14.1%) | 14 (9.2%) |
| Creating | 6 (4.0%) | 3 (2.0%) | 6 (4.0%) | 5 (3.3%) | 8 (5.4%) | 7 (4.6%) |

Applying averaged 43.0% in the 2021–2022 samples and ranged from 21.5% to 34.0% in 2023–2026. Analyzing was the largest group in each of the last four samples (48.0%–52.7%). Evaluating and Creating together rose from 6.7%–8.7% in 2021–2022 to 13.3%–19.5% in 2024–2026. The fitted lines in Panel B summarize the six annual shares. Earlier samples favor questions posted early in the UTC day. The monthly totals include only questions still available at collection time. These comparisons cannot identify the cause of the decline or measure the effect of ChatGPT.

## Train and benchmark a Bloom’s text classifier

[train_bloom_classifier.py](train_bloom_classifier.py) compares two baselines and seven trained configurations. All nine use the same stratified five-fold cross-validation splits from 2021–2025 (749 questions) and a separate 2026 test set (152 questions). The selection rule ranks models by validation macro-F1, breaking ties by validation accuracy. The saved title and body provide the inputs. Each training fold determines its own vocabulary and the scaling of the 21 extra cues, which include error messages, code length and wording. The network figures use [manual labels](results/question_labels.csv) throughout.

Run these commands from the repository root to regenerate [classifier_benchmark.csv](results/classifier_benchmark.csv), [classifier_per_class.csv](results/classifier_per_class.csv), [classifier_predictions_2026.csv](results/classifier_predictions_2026.csv), [classifier_summary.json](results/classifier_summary.json), and [bloom_classifier_eval.png](results/bloom_classifier_eval.png), then run the [classifier unit tests](tests/test_bloom_classifier.py).

```sh
python train_bloom_classifier.py
python -B -m unittest discover -s tests -v
```

| Model | 5-Fold CV Acc (`2021–2025`) | 5-Fold CV Macro-F1 | Unseen `2026` Acc | Unseen `2026` Macro-F1 |
| --- | ---: | ---: | ---: | ---: |
| Majority Baseline (`Analyzing`) | 48.06% | 10.82% | 48.03% | 10.81% |
| ACM Verb-Keyword Baseline | 20.16% | 12.86% | 20.39% | 12.25% |
| Multinomial NB (Unigrams) | 58.34% | 30.97% | 54.61% | 30.20% |
| Multinomial NB (+Domain Cues) | 59.81% | 31.00% | 61.18% | 35.72% |
| Complement NB (Unigrams) | 60.35% | 25.50% | 59.87% | 27.23% |
| Complement NB (+Domain Cues) | 63.95% | 26.82% | 63.16% | 34.14% |
| Decision Tree (+Domain Cues) | 36.58% | 26.38% | 25.66% | 21.50% |
| Linear SVM (Unigrams) | 63.42% | 29.01% | 62.50% | 35.33% |
| **Linear SVM (+Domain Cues)** *(CV-selected)* | **68.62%** | **35.82%** | **65.13%** | **38.09%** |

Extra cues improved 2026 accuracy and macro-F1 in all three paired comparisons. Accuracy increased by 6.6 percentage points for Multinomial Naive Bayes, 3.3 for Complement Naive Bayes and 2.6 for the linear SVM. The decision tree was tested only with extra cues. The verb baseline reached 20.39% accuracy. A verb can describe earlier work even when the question asks for something else.

The selected SVM classified 99 of 152 questions correctly. Its F1 scores were 0.776 for Analyzing, 0.674 for Applying and 0.538 for Evaluating. Recall was 0.400 for Understanding and zero for Remembering and Creating. The [manual review](docs/verification.md) separates agreement with the chosen label from matches to an alternative interpretation.

## Known bugs & limitations

No blocking bugs remain in the offline pipeline (`16/16` unit tests pass). Known limitations and minor display quirks are documented transparently below:

- **Top-20 graph readability filter:** [plot_network.py](plot_network.py) and [plot_bloom_network.py](plot_bloom_network.py) plot the 20 most active users (`14/48` aggregate edges, `17/51` Bloom edges) to prevent visual clutter. Full-graph data and centrality/HITS metrics for all 66 users remain in [nodes.csv](results/nodes.csv), [edges.csv](results/edges.csv), [bloom_edges.csv](results/bloom_edges.csv), and [metrics.csv](results/metrics.csv).
- **Central node label fit:** On [network.png](results/network.png), the 8-digit user ID `32863643` fits tightly inside the central node circle at low zoom levels; [network_explained.png](results/network_explained.png) provides an annotated companion view.
- **Rare classes in automated classification.** Remembering and Creating accounted for just 2.7% and 3.7% of the 749 training questions. The selected SVM missed all four Remembering and all seven Creating questions in the 2026 test set. Predictions are used only for benchmarking and error analysis.
- **Live API drift:** Rerunning [collect.py](collect.py) or [collect_era_samples.py](collect_era_samples.py) against the live Stack Exchange API requires network access and may reflect post-collection answers, edits, or deletions compared with the frozen snapshots in `data/`.
- **Labeling and sampling.** One reviewer labeled all 901 questions and retained all 10 labels in a [spot-check](docs/verification.md). The weekly network snapshot was collected on December 1, 2026 UTC. The six November samples and monthly totals were collected on December 2 UTC. Deleted questions are missing from these counts.

## Verification & AI assistance disclosure

Full test inputs, expected vs. observed outputs, pass criteria, end-to-end real-data trace (`25441514 → 32863643`), and the 10-question Bloom’s label spot-check are documented in [docs/verification.md](docs/verification.md). See [AI-Usage.md](AI-Usage.md) for the AI assistance disclosure.
