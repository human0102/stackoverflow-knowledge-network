import csv
import json
import unittest
from pathlib import Path

from build_bloom_edges import BLOOM_LEVELS
from train_bloom_classifier import (
    DOMAIN_FEATURE_NAMES,
    TEST_YEARS,
    TRAIN_YEARS,
    AcmVerbKeywordBaseline,
    MajorityBaseline,
    build_feature_union,
    extract_domain_vector,
    load_labeled_cohorts,
    split_prose_and_code,
)


class BloomClassifierTest(unittest.TestCase):
    def test_split_prose_and_code_separates_pre_blocks(self):
        html_body = (
            "<p>Why am I getting <code>KeyError</code>?</p>"
            "<pre><code>Traceback (most recent call last):\n"
            "  File 'app.py', line 1\nKeyError: 'x'</code></pre>"
            "<p>Check <a href='https://example.com'>docs</a>.</p>"
        )
        prose, code, n_pre, n_inline, n_links, n_lists = split_prose_and_code(html_body)
        self.assertEqual(n_pre, 1)
        self.assertEqual(n_inline, 1)
        self.assertEqual(n_links, 1)
        self.assertEqual(n_lists, 0)
        self.assertIn("KeyError", prose)
        self.assertNotIn("app.py", prose)
        self.assertIn("Traceback", code)

    def test_domain_features_detect_error_and_compare_cues(self):
        rec_err = {
            "title": "Why does my script raise ValueError?",
            "prose": "My code fails with ValueError instead of returning a list.",
            "code": "Traceback (most recent call last):\nValueError: invalid literal",
            "n_pre": 1,
            "n_inline": 0,
            "n_links": 0,
            "n_lists": 0,
        }
        vec_err = dict(zip(DOMAIN_FEATURE_NAMES, extract_domain_vector(rec_err)))
        self.assertEqual(vec_err["title_starts_why"], 1.0)
        self.assertEqual(vec_err["has_traceback"], 1.0)
        self.assertGreaterEqual(vec_err["title_error_cues"], 1.0)
        self.assertEqual(vec_err["title_has_compare"], 0.0)

        rec_eval = {
            "title": "Pandas vs Polars: which is better for large CSVs?",
            "prose": "Should I use Polars or Pandas for faster performance and best practice?",
            "code": "",
            "n_pre": 0,
            "n_inline": 0,
            "n_links": 0,
            "n_lists": 0,
        }
        vec_eval = dict(zip(DOMAIN_FEATURE_NAMES, extract_domain_vector(rec_eval)))
        self.assertEqual(vec_eval["title_has_compare"], 1.0)
        self.assertGreaterEqual(vec_eval["cue_evaluating"], 3.0)
        self.assertEqual(vec_eval["has_traceback"], 0.0)

    def test_minmax_clipping_keeps_unseen_test_non_negative(self):
        train_recs = [
            {
                "title": "How to sort a python list",
                "prose": "How do I sort a list of dicts by key?",
                "code": "x = [1, 2]",
                "n_pre": 1,
                "n_inline": 1,
                "n_links": 0,
                "n_lists": 0,
            },
            {
                "title": "Why does my loop raise KeyError",
                "prose": "My loop fails with KeyError on missing keys.",
                "code": "Traceback (most recent call last):\nKeyError: 'a'",
                "n_pre": 2,
                "n_inline": 2,
                "n_links": 1,
                "n_lists": 1,
            },
        ]
        # Unseen test record has values below train_min (0 words/blocks) and above train_max
        test_recs = [
            {
                "title": "Help",
                "prose": "",
                "code": "",
                "n_pre": 0,
                "n_inline": 0,
                "n_links": 0,
                "n_lists": 0,
            },
            {
                "title": "A very long title with many extra words beyond training max range",
                "prose": "error " * 40,
                "code": "x = 1\n" * 50,
                "n_pre": 10,
                "n_inline": 10,
                "n_links": 5,
                "n_lists": 5,
            },
        ]
        fu = build_feature_union(use_tfidf=False, include_domain=True, min_df=1)
        fu.fit(train_recs, ["Applying", "Analyzing"])
        X_test = fu.transform(test_recs)
        self.assertGreaterEqual(float(X_test.min()), 0.0)

    def test_baselines_on_synthetic_fixture(self):
        recs = [
            {"title": "Compare list vs tuple", "prose": "Evaluate and benchmark both."},
            {"title": "Design a plugin system", "prose": "Architect and build a framework."},
            {"title": "Unmatched post", "prose": "Hello world."},
        ]
        y = ["Analyzing", "Analyzing", "Applying"]

        maj = MajorityBaseline().fit(recs, y)
        self.assertEqual(list(maj.predict(recs)), ["Analyzing", "Analyzing", "Analyzing"])

        kw = AcmVerbKeywordBaseline().fit(recs, y)
        preds = list(kw.predict(recs))
        self.assertEqual(preds[0], "Evaluating")
        self.assertEqual(preds[1], "Creating")
        self.assertEqual(preds[2], "Analyzing")

    def test_cohorts_disjoint_and_leak_free(self):
        root = Path(__file__).resolve().parent.parent
        train_recs = load_labeled_cohorts(root, TRAIN_YEARS)
        test_recs = load_labeled_cohorts(root, TEST_YEARS)
        self.assertEqual(len(train_recs), 749)
        self.assertEqual(len(test_recs), 152)

        train_ids = {r["question_id"] for r in train_recs}
        test_ids = {r["question_id"] for r in test_recs}
        self.assertEqual(len(train_ids), 749)
        self.assertEqual(len(test_ids), 152)
        self.assertFalse(train_ids & test_ids, "Train and temporal holdout share question IDs.")

        forbidden_fields = {"acm_verb", "supporting_phrase", "rationale", "answers"}
        for rec in train_recs[:5] + test_recs[:5]:
            self.assertFalse(forbidden_fields & set(rec.keys()))

    def test_saved_benchmark_artifacts_consistent(self):
        root = Path(__file__).resolve().parent.parent
        results_dir = root / "results"
        summary_path = results_dir / "classifier_summary.json"
        preds_path = results_dir / "classifier_predictions_2026.csv"
        bench_path = results_dir / "classifier_benchmark.csv"
        per_class_path = results_dir / "classifier_per_class.csv"
        fig_path = results_dir / "bloom_classifier_eval.png"

        for p in (summary_path, preds_path, bench_path, per_class_path, fig_path):
            self.assertTrue(p.exists(), f"Missing artifact: {p.name}")

        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertEqual(summary["n_total"], 901)
        self.assertEqual(summary["n_train"], 749)
        self.assertEqual(summary["n_test"], 152)

        best_id = summary["best_model_selected_by_cv_macro_f1"]
        best = summary["models"][best_id]
        maj = summary["models"]["majority"]
        self.assertGreater(best["cv_2021_2025"]["accuracy"], maj["cv_2021_2025"]["accuracy"])
        self.assertGreater(best["cv_2021_2025"]["macro_f1"], maj["cv_2021_2025"]["macro_f1"])
        self.assertGreater(best["holdout_2026"]["accuracy"], maj["holdout_2026"]["accuracy"])
        self.assertGreater(best["holdout_2026"]["macro_f1"], maj["holdout_2026"]["macro_f1"])

        # Confusion matrix row sums equal 2026 true class counts
        cm = best["holdout_2026"]["confusion_matrix"]
        for idx, level in enumerate(BLOOM_LEVELS):
            self.assertEqual(sum(cm[idx]), summary["test_class_counts"][level])

        with preds_path.open(encoding="utf-8", newline="") as f:
            pred_rows = list(csv.DictReader(f))
        self.assertEqual(len(pred_rows), 152)
        self.assertEqual(sum(1 for r in pred_rows if r["in_core_nov1_7"] == "true"), 49)
