# Stack Overflow knowledge network

For this solo Learning Analytics project, I mapped who answered whom on Stack Overflow using 49 questions tagged `python` from November 1–7, 2026. I asked AI to label each question by Bloom’s level to show what kind of help the asker wanted.

I also compared Bloom’s levels across six November samples from 2021 to 2026 and tested how well text classifiers could predict the labels. Those samples contain 901 questions, including the 49 in the network.

- **Final PDF report:** [docs/report.pdf](docs/report.pdf) ([HTML source](docs/report.html))
- **Verification & test evidence:** [docs/verification.md](docs/verification.md) (`16/16` unit tests passing offline)
- **AI usage disclosure:** [AI-Usage.md](AI-Usage.md)

## Quick start (offline reproduction & tests)

Run these commands from the repository root. I used Python 3.12 and the versions in [requirements.txt](requirements.txt). Once the dependencies are installed, the scripts use the saved posts and labels to rebuild the tables and figures offline.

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

All planned features are implemented and tested.

| Planned feature | Code | Saved data / outputs | Tests | Status |
| --- | --- | --- | --- | --- |
| 1. Reproducible API data collection | [collect.py](collect.py) | [data/2026-11-01_to_2026-11-07/](data/2026-11-01_to_2026-11-07/) (`questions.csv`, `answers.csv`, `metadata.json`) | Snapshot checks below and [label coverage](tests/test_question_labels.py) | Complete |
| 2. User activity node table | [build_nodes.py](build_nodes.py) | [results/nodes.csv](results/nodes.csv) (`66` users, `107` posts) | [test_build_bloom_edges.py](tests/test_build_bloom_edges.py) | Complete |
| 3. Directed answerer-to-asker edges | [build_edges.py](build_edges.py) | [results/edges.csv](results/edges.csv) (`48` pairs, `7` self-answers excl.) | [test_build_edges.py](tests/test_build_edges.py) | Complete |
| 4. Original network visualization | [plot_network.py](plot_network.py) | [results/network.png](results/network.png), [results/network_explained.png](results/network_explained.png) | Visual inspection | Complete |
| 5. Centrality & weighted HITS metrics | [compute_metrics.py](compute_metrics.py) | [results/metrics.csv](results/metrics.csv) (all `66` users; top `20` flagged) | [test_compute_metrics.py](tests/test_compute_metrics.py) | Complete |
| 6. AI-assisted Bloom’s taxonomy labeling | ACM CCECC rubric | [results/question_labels.csv](results/question_labels.csv) (`49` core questions) | [test_question_labels.py](tests/test_question_labels.py) & [docs/verification.md](docs/verification.md) | Complete |
| 7. Bloom-split edges & 6-panel network | [build_bloom_edges.py](build_bloom_edges.py), [plot_bloom_network.py](plot_bloom_network.py) | [results/bloom_edges.csv](results/bloom_edges.csv) (`51` edges), [results/bloom_network.png](results/bloom_network.png) | [test_build_bloom_edges.py](tests/test_build_bloom_edges.py) | Complete |
| 8. Extension: 2021–2026 Bloom’s shift | [collect_era_samples.py](collect_era_samples.py), [plot_bloom_trend.py](plot_bloom_trend.py) | `data/2021-11_sample/`–`2026-11_sample/`, `results/question_labels_*_nov.csv`, [results/bloom_era_trend.png](results/bloom_era_trend.png) | [test_bloom_trend.py](tests/test_bloom_trend.py) | Complete |
| 9. Extension: Bloom’s text classifier | [train_bloom_classifier.py](train_bloom_classifier.py) | `results/classifier_*.{csv,json}`, [results/bloom_classifier_eval.png](results/bloom_classifier_eval.png) | [test_bloom_classifier.py](tests/test_bloom_classifier.py) | Complete |
| 10. Verification evidence & final report | — | [docs/verification.md](docs/verification.md), [docs/report.pdf](docs/report.pdf), [AI-Usage.md](AI-Usage.md) | `16/16` unit tests passing | Complete |

## Project dataset

I chose `python` because many introductory programming courses use it. The tag tells us what people posted about, but their student status is unknown. Limiting the sample to one week made it practical to read every question.

The sample covers questions created November 1–7, 2026 UTC and all answers available when I collected them on December 1. The API returned 49 questions and 58 answers from 66 users. Forty questions received at least one answer. Excluding seven self-answers left 48 distinct answerer-to-asker pairs. Three pairs interacted on two questions each.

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

[nodes.csv](results/nodes.csv) lists one row per participant.

```sh
python build_nodes.py data/2026-11-01_to_2026-11-07 results/nodes.csv
```

[build_nodes.py](build_nodes.py) counts each identifiable user's distinct questions and answers, including unanswered questions and self-answers. Their sum determines node activity. Rows are sorted by decreasing activity, with ties broken by ascending numeric user ID. Checking every row against the November source files confirmed 66 nodes and 107 posts (49 questions and 58 answers). User `32863643` has the highest activity, with 11 questions and 12 answers.

## Build the directed edge table

Build [edges.csv](results/edges.csv) and run the tests, including the [edge cases](tests/test_build_edges.py).

```sh
python build_edges.py data/2026-11-01_to_2026-11-07 results/edges.csv
python -B -m unittest discover -s tests -v
```

[build_edges.py](build_edges.py) joins each answer to its question. An edge points from `answerer_id` to `asker_id`. Its `weight` counts distinct questions answered between that ordered pair. For example, user `25441514` answered questions `80014095` and `80014112` from user `32863643`, giving that edge weight 2.

The November data produces 45 edges with weight 1 and three with weight 2. Seven self-answers were excluded from the edge table. All answers had identifiable endpoints. An independent count from the two source CSVs matched all 48 rows. The test fixture checks repeated answers to one question, reciprocal edges, self-answers, missing users, and an unanswered question.

## Draw the directed network

To draw the [network figure](results/network.png), use the node and edge tables from the previous steps.

```sh
python -m pip install -r requirements.txt
python plot_network.py results/nodes.csv results/edges.csv results/network.png
```

The figure shows the 20 most active users from the full 66-user graph, breaking activity ties by ascending numeric user ID. It retains the 14 arrows whose endpoints are both in that group, including all three weight-2 edges. Node area is proportional to posting activity. Arrows point from answerer to asker, and their width is proportional to the distinct questions answered. Five displayed users have no arrows to others in the displayed group and appear along the bottom.

## Compute network measures

Calculate [metrics.csv](results/metrics.csv) and check the [centrality and HITS tests](tests/test_compute_metrics.py).

```sh
python compute_metrics.py results/nodes.csv results/edges.csv results/metrics.csv
python -B -m unittest discover -s tests -v
```

[compute_metrics.py](compute_metrics.py) computes all four measures on the full 66-user, 48-edge directed graph and marks the 20 users shown in [network.png](results/network.png) with `displayed=true`. In-degree and out-degree centrality divide each user's distinct answerers or askers by 65 (`N - 1`). HITS uses the distinct-question edge weights with L1-normalized hub and authority scores.

User `32863643` has the highest in-degree centrality (`0.169231`, 11 answerers), out-degree centrality (`0.076923`, 5 askers) and authority score (`0.673104`). Their hub score rounds to `0.000000` because the five people they answered all have near-zero authority scores. Users `9407941` and `25441514` tie for the highest hub score (`0.143156`). Each answered two distinct questions from `32863643`. The two HITS scores describe different roles in the network. Neither measures technical expertise.

## Label questions by Bloom’s taxonomy

I asked AI to label each of the [49 questions](data/2026-11-01_to_2026-11-07/questions.csv) with one Bloom’s level using the [ACM CCECC computing verb table](https://ccecc.acm.org/assessment/blooms-for-computing). The [label file](results/question_labels.csv) records the verb, supporting text and reason for each choice. For ambiguous questions, the reason also explains which other level I considered.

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

Build [bloom_edges.csv](results/bloom_edges.csv), draw the [six panels](results/bloom_network.png) and run the [edge checks](tests/test_build_bloom_edges.py).

```sh
python build_bloom_edges.py data/2026-11-01_to_2026-11-07 results/question_labels.csv results/bloom_edges.csv
python plot_bloom_network.py results/nodes.csv results/edges.csv results/bloom_edges.csv results/bloom_network.png
python -B -m unittest discover -s tests -v
```

[build_bloom_edges.py](build_bloom_edges.py) uses `question_id` to look up the level of each answered question. It counts distinct questions for each answerer, asker and level, with the same exclusions as [build_edges.py](build_edges.py). For every pair, the weights across levels add up to the weight in [edges.csv](results/edges.csv).

The 48 pairs produced 51 edges because each pair with weight 2 covered two levels.

| Answerer → asker | One question | Other question |
| --- | --- | --- |
| `9407941 → 32863643` | Understanding | Applying |
| `25441514 → 32863643` | Applying | Analyzing |
| `32863643 → 33281577` | Applying | Creating |

One question can receive answers from several people or none. The table below counts questions and edges separately.

| Bloom’s level | Questions (49) | Full-graph edges (51) | Top-20 edges (17) |
| --- | ---: | ---: | ---: |
| Remembering | 1 | 0 | 0 |
| Understanding | 3 | 3 | 2 |
| Applying | 16 | 16 | 4 |
| Analyzing | 18 | 19 | 5 |
| Evaluating | 6 | 7 | 3 |
| Creating | 5 | 6 | 3 |

[plot_bloom_network.py](plot_bloom_network.py) uses the same 20 users, positions and scales for node area and arrow width as [network.png](results/network.png). The Remembering panel is empty because the only question at that level received a self-answer.

## Compare Bloom’s levels across 2021–2026

[collect_era_samples.py](collect_era_samples.py) took the first five available `python` questions per UTC day each November from 2021 to 2025. That gave 150 questions per year through 2024 and 149 in 2025. For November 2026, I included all 152 available questions. The [2021 labels](results/question_labels_2021_nov.csv) through the [2026 labels](results/question_labels_2026_nov.csv) use the same ACM CCECC verb table. All 49 network questions kept their original levels.

The API returned 99.2% fewer questions for November 2026 than for November 2021. From 2021 through 2026 the November totals were 19,865, 18,628, 6,648, 2,498, 624 and 152. The table below shows the breakdown for the questions I labeled from each month.

Rebuild the [trend chart](results/bloom_era_trend.png) and check the [yearly samples](tests/test_bloom_trend.py).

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

[train_bloom_classifier.py](train_bloom_classifier.py) compares two baselines and seven trained configurations. All nine use the same stratified five-fold cross-validation splits from 2021–2025 (749 questions) and a separate 2026 test set (152 questions). The selection rule ranks models by validation macro-F1, breaking ties by validation accuracy. The saved title and body provide the inputs. Each training fold determines its own vocabulary and the scaling of the 21 extra cues, which include error messages, code length and wording. The network figures use [AI-assisted reference labels](results/question_labels.csv) throughout.

Training saves the [model comparison](results/classifier_benchmark.csv), [scores by level](results/classifier_per_class.csv), [2026 predictions](results/classifier_predictions_2026.csv), [full results](results/classifier_summary.json) and [evaluation figure](results/bloom_classifier_eval.png). The [classifier tests](tests/test_bloom_classifier.py) check the inputs, data split and saved results.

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

I found no blocking bugs in the offline run. The following limitations remain.

- **Connections outside the top 20.** The [main graph](results/network.png) shows 14 of 48 edges. The [Bloom’s panels](results/bloom_network.png) show 17 of 51. The full [node](results/nodes.csv), [edge](results/edges.csv), [Bloom’s edge](results/bloom_edges.csv) and [metrics](results/metrics.csv) tables include all participants and connections.
- **Small labels.** The ID `32863643` can be hard to read inside the central node. The [annotated graph](results/network_explained.png) identifies that user and explains the thicker arrows.
- **Rare classes in automated classification.** Remembering and Creating accounted for just 2.7% and 3.7% of the 749 training questions. The selected SVM missed all four Remembering and all seven Creating questions in the 2026 test set. Predictions are used only for benchmarking and error analysis.
- **Changes to live data.** New answers, edits or deletions can change what [collect.py](collect.py) and [collect_era_samples.py](collect_era_samples.py) return. Use the saved files in [data/](data/) to reproduce the report.
- **Labeling and sampling.** I asked AI to label all 901 questions. I [manually checked 10 of the 49 network questions](docs/verification.md) against the original posts and kept all 10 labels. The weekly network snapshot was collected on December 1, 2026 UTC. The six November samples and monthly totals were collected on December 2 UTC. Deleted questions are missing from these counts.

## Verification & AI assistance disclosure

[Verification notes](docs/verification.md) list the inputs, expected and actual outputs, and pass criteria for all 16 tests. They also show how two real questions produced the edge `25441514 → 32863643` and explain how I checked 10 Bloom’s labels. See [AI-Usage.md](AI-Usage.md) for the AI assistance disclosure.
