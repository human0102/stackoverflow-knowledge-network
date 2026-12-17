# AI Usage Disclosure

I used AI assistance to label Stack Overflow questions by Bloom’s taxonomy. The labels reflect the task each asker requested, using the question title, body and ACM CCECC computing verb table. The dataset contains 901 labeled questions, including the 49 used to build the network.

I manually checked 10 of the 49 network questions against the original posts, covering all six levels and the five cases with two plausible labels. I kept all 10 labels. The [verification notes](docs/verification.md) explain those decisions. The classifiers were evaluated against the saved labels. Their predictions did not determine the network edges.

I also used AI assistance to draft Python scripts for data collection, network construction, visualization, metric calculation and unit testing, and to organize and revise the report. I checked the reported results against the saved data.
