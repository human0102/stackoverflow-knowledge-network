import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from compute_metrics import (
    compute_degree_centrality,
    compute_metrics,
    compute_weighted_hits,
)


class NetworkMetricsTest(unittest.TestCase):
    def test_two_node_directed_edge_roles(self):
        # A (1) answers B (2): A is the sole hub, B is the sole authority.
        nodes = [1, 2]
        edges = [(1, 2, 1)]

        in_deg, out_deg, in_cent, out_cent = compute_degree_centrality(nodes, edges)
        hubs, authorities = compute_weighted_hits(nodes, edges)

        self.assertEqual(in_deg, {1: 0, 2: 1})
        self.assertEqual(out_deg, {1: 1, 2: 0})
        self.assertAlmostEqual(in_cent[1], 0.0)
        self.assertAlmostEqual(in_cent[2], 1.0)
        self.assertAlmostEqual(out_cent[1], 1.0)
        self.assertAlmostEqual(out_cent[2], 0.0)
        self.assertAlmostEqual(hubs[1], 1.0)
        self.assertAlmostEqual(hubs[2], 0.0)
        self.assertAlmostEqual(authorities[1], 0.0)
        self.assertAlmostEqual(authorities[2], 1.0)

    def test_weighted_hits_and_isolate(self):
        # User 1 answers user 3 on 2 questions; user 2 answers user 3 on 1 question; user 4 is isolated.
        nodes = [1, 2, 3, 4]
        edges = [(1, 3, 2), (2, 3, 1)]

        _, _, in_cent, out_cent = compute_degree_centrality(nodes, edges)
        hubs, authorities = compute_weighted_hits(nodes, edges)

        self.assertAlmostEqual(in_cent[3], 2 / 3)
        self.assertAlmostEqual(out_cent[1], 1 / 3)
        self.assertAlmostEqual(out_cent[2], 1 / 3)
        self.assertAlmostEqual(in_cent[4], 0.0)
        self.assertAlmostEqual(out_cent[4], 0.0)

        self.assertAlmostEqual(authorities[3], 1.0)
        self.assertAlmostEqual(hubs[1], 2 / 3)
        self.assertAlmostEqual(hubs[2], 1 / 3)
        self.assertAlmostEqual(hubs[3], 0.0)
        self.assertAlmostEqual(hubs[4], 0.0)
        self.assertAlmostEqual(authorities[4], 0.0)

    def test_compute_metrics_csv_output(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            nodes_csv = root / "nodes.csv"
            edges_csv = root / "edges.csv"
            output_csv = root / "metrics.csv"

            nodes_csv.write_text(
                "user_id,questions_asked,answers_posted,activity\n"
                "10,0,2,2\n"
                "20,2,0,2\n",
                encoding="utf-8",
            )
            edges_csv.write_text(
                "answerer_id,asker_id,weight\n"
                "10,20,2\n",
                encoding="utf-8",
            )

            compute_metrics(nodes_csv, edges_csv, output_csv)

            with output_csv.open(encoding="utf-8", newline="") as result:
                rows = list(csv.DictReader(result))

            self.assertEqual(rows, [
                {
                    "user_id": "10",
                    "activity": "2",
                    "displayed": "true",
                    "in_degree": "0",
                    "out_degree": "1",
                    "in_degree_centrality": "0.000000",
                    "out_degree_centrality": "1.000000",
                    "hub_score": "1.000000",
                    "authority_score": "0.000000",
                },
                {
                    "user_id": "20",
                    "activity": "2",
                    "displayed": "true",
                    "in_degree": "1",
                    "out_degree": "0",
                    "in_degree_centrality": "1.000000",
                    "out_degree_centrality": "0.000000",
                    "hub_score": "0.000000",
                    "authority_score": "1.000000",
                },
            ])
