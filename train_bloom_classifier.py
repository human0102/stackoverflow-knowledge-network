"""Train and benchmark Learning Analytics Bloom's taxonomy text classifiers across 2021-2026 cohorts.

Uses only title and question body text available at posting time (no data leakage),
combining word unigrams with min-max-normalized domain linguistic/structural cues
fit strictly inside each training fold. Evaluates all models on identical splits:
  1. Stratified 5-fold cross-validation on 2021-2025 (n = 749)
  2. Unseen temporal holdout: train on 2021-2025 (n = 749), test on 2026 (n = 152)

Verified manual labels in results/question_labels.csv remain the ground truth for
all network figures; this benchmark evaluates automated labeling performance and
error patterns.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin, clone
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import ComplementNB, MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MinMaxScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from build_bloom_edges import BLOOM_LEVELS


DARK_TEXT = "#13243b"
SUBTLE_TEXT = "#475569"

TRAIN_YEARS = (2021, 2022, 2023, 2024, 2025)
TEST_YEARS = (2026,)

# ACM CCECC Bloom's for Computing action verbs (https://ccecc.acm.org/assessment/blooms-for-computing)
# Used exclusively by the rule-based keyword baseline.
ACM_CCECC_VERBS = {
    "Remembering": (
        "define",
        "duplicate",
        "identify",
        "label",
        "list",
        "memorize",
        "name",
        "order",
        "recall",
        "recognize",
        "relate",
        "repeat",
        "reproduce",
        "state",
    ),
    "Understanding": (
        "classify",
        "convert",
        "defend",
        "describe",
        "discuss",
        "distinguish",
        "estimate",
        "explain",
        "express",
        "extend",
        "generalize",
        "infer",
        "interpret",
        "locate",
        "paraphrase",
        "predict",
        "report",
        "rewrite",
        "summarize",
        "translate",
    ),
    "Applying": (
        "apply",
        "change",
        "choose",
        "code",
        "compute",
        "configure",
        "demonstrate",
        "execute",
        "implement",
        "manipulate",
        "modify",
        "operate",
        "prepare",
        "produce",
        "run",
        "schedule",
        "show",
        "sketch",
        "solve",
        "use",
    ),
    "Analyzing": (
        "analyze",
        "analyse",
        "break down",
        "categorize",
        "compare",
        "contrast",
        "debug",
        "deconstruct",
        "diagnose",
        "diagram",
        "differentiate",
        "discriminate",
        "examine",
        "experiment",
        "inspect",
        "investigate",
        "outline",
        "question",
        "separate",
        "test",
        "trace",
        "troubleshoot",
    ),
    "Evaluating": (
        "appraise",
        "argue",
        "assess",
        "benchmark",
        "check",
        "conclude",
        "criticize",
        "critique",
        "decide",
        "evaluate",
        "judge",
        "justify",
        "measure",
        "prioritize",
        "prove",
        "rank",
        "rate",
        "recommend",
        "review",
        "select",
        "support",
        "validate",
        "value",
        "verify",
    ),
    "Creating": (
        "architect",
        "assemble",
        "build",
        "combine",
        "compile",
        "compose",
        "construct",
        "create",
        "design",
        "develop",
        "devise",
        "formulate",
        "generate",
        "invent",
        "make",
        "originate",
        "plan",
        "propose",
        "synthesize",
    ),
}

PRE_CODE_RE = re.compile(r"<pre\b[^>]*>.*?</pre>", flags=re.IGNORECASE | re.DOTALL)
INLINE_CODE_RE = re.compile(r"<code\b[^>]*>.*?</code>", flags=re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
WORD_RE = re.compile(r"[a-zA-Z_][a-zA-Z0-9_']+")
LINK_RE = re.compile(r"<a\b", flags=re.IGNORECASE)
LIST_ITEM_RE = re.compile(r"<li\b", flags=re.IGNORECASE)

ERROR_PATTERNS = re.compile(
    r"\b("
    r"traceback|exception|errno|segfault|crash(?:es|ed|ing)?|bug|bugs|"
    r"error|errors|fail(?:s|ed|ing|ure)?|broken|wrong|unexpected|"
    r"keyerror|typeerror|valueerror|attributeerror|importerror|"
    r"modulenotfounderror|indexerror|syntaxerror|runtimeerror|"
    r"filenotfounderror|nameerror|zerodivisionerror|oserror|ioerror|"
    r"assertionerror|recursionerror|memoryerror|unicode\w*error|"
    r"not working|doesn'?t work|does not work|won'?t work|isn'?t working|"
    r"instead of|getting none|returns? none|gives? nan|empty output"
    r")\b",
    flags=re.IGNORECASE,
)

REMEMBERING_PATTERNS = re.compile(
    r"\b("
    r"what is the name|what syntax|which operator|standard operator|"
    r"built-?in function|built-?in method|is there a (?:built-?in|standard|native)|"
    r"what does .* stand for|what tool|which tool|which library|what module|"
    r"exact syntax|documentation for|official name|what symbol|what keyword"
    r")\b",
    flags=re.IGNORECASE,
)

UNDERSTANDING_PATTERNS = re.compile(
    r"\b("
    r"explain|why does|why is|why are|why do|how does .* work|"
    r"difference between|what is the difference|what'?s the difference|"
    r"understand|understanding|meaning of|what does .* mean|"
    r"under the hood|conceptually|clarify|clarification|interpret|"
    r"how .* internally|mechanism behind|reason why"
    r")\b",
    flags=re.IGNORECASE,
)

APPLYING_PATTERNS = re.compile(
    r"\b("
    r"how to|how do i|how can i|how would i|is there a way to|"
    r"convert|parse|extract|filter|sort|merge|join|split|replace|"
    r"install|configure|import|plot|read|write|load|save|format|"
    r"iterate|loop through|regex|match|append|insert|delete|remove|"
    r"select|group by|aggregate|calculate|compute|implement"
    r")\b",
    flags=re.IGNORECASE,
)

ANALYZING_PATTERNS = re.compile(
    r"\b("
    r"why am i getting|why do i get|why does my|why is my|why isn'?t|"
    r"why won'?t|debug|diagnose|troubleshoot|investigate|trace|"
    r"issue|problem|weird|strange|stuck|mismatch|infinite loop|"
    r"hangs?|freezes?|slowly|timeout|deadlock|race condition|"
    r"fix this|solve this error|resolve this error|what am i doing wrong"
    r")\b",
    flags=re.IGNORECASE,
)

EVALUATING_PATTERNS = re.compile(
    r"\b("
    r"best practice|best way|better way|better approach|which is better|"
    r"versus|vs\.?|compare|comparison|pros and cons|trade-?offs?|"
    r"recommend(?:ed|ation)?|should i use|should i|is it (?:safe|good|bad|better|ok|okay)|"
    r"performance|faster|efficient|efficiency|optimize|optimization|"
    r"benchmark|idiomatic|pythonic|drawbacks?|advantages?|disadvantages?|"
    r"evaluate|assess|critique|worth it|overhead|pitfalls?|alternatives?"
    r")\b",
    flags=re.IGNORECASE,
)

CREATING_PATTERNS = re.compile(
    r"\b("
    r"design|architect(?:ure)?|structure my|how should i (?:structure|organize|design)|"
    r"build a|create a (?:custom|new|complete|full)|from scratch|"
    r"framework|pipeline|workflow|system|scalable|extensible|reusable|"
    r"plugin|custom class|design pattern|architecture for|generalize|"
    r"compose|blueprint|modular|end-?to-?end"
    r")\b",
    flags=re.IGNORECASE,
)

DOMAIN_FEATURE_NAMES = (
    "title_word_count",
    "prose_word_count",
    "question_mark_count",
    "code_block_count",
    "inline_code_count",
    "code_char_ratio",
    "link_count",
    "list_item_count",
    "title_error_cues",
    "body_error_cues",
    "cue_remembering",
    "cue_understanding",
    "cue_applying",
    "cue_analyzing",
    "cue_evaluating",
    "cue_creating",
    "title_starts_why",
    "title_starts_how",
    "title_starts_what_which",
    "title_has_compare",
    "has_traceback",
)


def strip_html(raw_html: str) -> str:
    text = TAG_RE.sub(" ", raw_html or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def split_prose_and_code(body_html: str) -> tuple[str, str, int, int, int, int]:
    """Separate non-code prose from <pre> code blocks and count HTML structural elements."""
    raw = body_html or ""
    code_blocks = PRE_CODE_RE.findall(raw)
    code_text = " ".join(strip_html(block) for block in code_blocks)
    prose_html = PRE_CODE_RE.sub(" ", raw)
    inline_code_count = len(INLINE_CODE_RE.findall(prose_html))
    link_count = len(LINK_RE.findall(prose_html))
    list_item_count = len(LIST_ITEM_RE.findall(prose_html))
    prose_text = strip_html(prose_html)
    return prose_text, code_text, len(code_blocks), inline_code_count, link_count, list_item_count


def load_labeled_cohorts(root: Path, years: tuple[int, ...]) -> list[dict]:
    """Load question title/body paired with verified Bloom's labels (title/body only)."""
    records: list[dict] = []
    for year in years:
        questions_path = root / "data" / f"{year}-11_sample" / "questions.csv"
        labels_path = root / "results" / f"question_labels_{year}_nov.csv"
        with questions_path.open(encoding="utf-8", newline="") as source:
            questions = {row["question_id"]: row for row in csv.DictReader(source)}
        with labels_path.open(encoding="utf-8", newline="") as source:
            for row in csv.DictReader(source):
                qid = row["question_id"]
                q = questions[qid]
                prose, code, n_pre, n_inline, n_links, n_lists = split_prose_and_code(
                    q["body_html"]
                )
                records.append(
                    {
                        "question_id": qid,
                        "year": year,
                        "title": html.unescape(q["title"] or "").strip(),
                        "body_html": q["body_html"] or "",
                        "prose": prose,
                        "code": code,
                        "n_pre": n_pre,
                        "n_inline": n_inline,
                        "n_links": n_links,
                        "n_lists": n_lists,
                        "bloom_level": row["bloom_level"],
                    }
                )
    return records


def extract_domain_vector(record: dict) -> list[float]:
    """Compute leak-free linguistic & structural features from title and body_html."""
    title = record["title"]
    prose = record["prose"]
    code = record["code"]
    full_prose = f"{title} {prose}"
    full_text = f"{title} {prose} {code}"

    title_words = WORD_RE.findall(title)
    prose_words = WORD_RE.findall(prose)
    total_chars = len(prose) + len(code)
    code_ratio = (len(code) / total_chars) if total_chars > 0 else 0.0

    title_lower = title.lower().strip()
    starts_why = 1.0 if re.match(r"^why\b", title_lower) else 0.0
    starts_how = 1.0 if re.match(r"^how\b", title_lower) else 0.0
    starts_what_which = 1.0 if re.match(r"^(?:what|which)\b", title_lower) else 0.0
    title_has_compare = (
        1.0
        if re.search(
            r"\b(?:vs\.?|versus|better|best|compare|difference|should i|pros and cons)\b",
            title_lower,
        )
        else 0.0
    )
    has_traceback = (
        1.0
        if re.search(
            r"traceback \(most recent call last\)|\b[A-Z][a-zA-Z]+Error:",
            full_text,
        )
        else 0.0
    )

    return [
        float(len(title_words)),
        float(len(prose_words)),
        float(full_prose.count("?")),
        float(record["n_pre"]),
        float(record["n_inline"]),
        float(code_ratio),
        float(record["n_links"]),
        float(record["n_lists"]),
        float(len(ERROR_PATTERNS.findall(title))),
        float(len(ERROR_PATTERNS.findall(f"{prose} {code}"))),
        float(len(REMEMBERING_PATTERNS.findall(full_prose))),
        float(len(UNDERSTANDING_PATTERNS.findall(full_prose))),
        float(len(APPLYING_PATTERNS.findall(full_prose))),
        float(len(ANALYZING_PATTERNS.findall(full_prose))),
        float(len(EVALUATING_PATTERNS.findall(full_prose))),
        float(len(CREATING_PATTERNS.findall(full_prose))),
        starts_why,
        starts_how,
        starts_what_which,
        title_has_compare,
        has_traceback,
    ]


class TitleProseTextExtractor(BaseEstimator, TransformerMixin):
    """Extract combined title + non-code prose text (with title emphasized once)."""

    def __init__(self, repeat_title: int = 1):
        self.repeat_title = repeat_title

    def fit(self, X, y=None):
        self.is_fitted_ = True
        return self

    def transform(self, X):
        out = []
        for rec in X:
            title_part = " ".join([rec["title"]] * self.repeat_title)
            out.append(f"{title_part} {rec['prose']}".strip())
        return out


class DomainFeatureExtractor(BaseEstimator, TransformerMixin):
    """Extract numeric domain linguistic/structural features as a dense array."""

    def fit(self, X, y=None):
        self.is_fitted_ = True
        return self

    def transform(self, X):
        return np.asarray([extract_domain_vector(rec) for rec in X], dtype=np.float64)


class DenseToSparse(BaseEstimator, TransformerMixin):
    """Convert dense scaled array to CSR sparse matrix for horizontal stacking."""

    def __init__(self, weight: float = 1.0):
        self.weight = weight

    def fit(self, X, y=None):
        self.is_fitted_ = True
        return self

    def transform(self, X):
        return csr_matrix(np.asarray(X, dtype=np.float64) * self.weight)


class MajorityBaseline(BaseEstimator, ClassifierMixin):
    """Predict the most frequent Bloom's class observed in training data."""

    def fit(self, X, y):
        counts = Counter(y)
        # Deterministic tie-break by canonical BLOOM_LEVELS order
        self.majority_class_ = max(
            BLOOM_LEVELS,
            key=lambda lvl: (counts.get(lvl, 0), -BLOOM_LEVELS.index(lvl)),
        )
        self.classes_ = np.array(BLOOM_LEVELS)
        return self

    def predict(self, X):
        return np.array([self.majority_class_] * len(X))


class AcmVerbKeywordBaseline(BaseEstimator, ClassifierMixin):
    """Rule-based baseline matching ACM CCECC computing verbs in title + prose."""

    def __init__(self, fallback: str = "Analyzing"):
        self.fallback = fallback

    def fit(self, X, y=None):
        self.classes_ = np.array(BLOOM_LEVELS)
        self._patterns = {
            level: [
                re.compile(rf"\b{re.escape(verb)}(?:s|ed|ing)?\b", flags=re.IGNORECASE)
                for verb in verbs
            ]
            for level, verbs in ACM_CCECC_VERBS.items()
        }
        return self

    def _predict_one(self, rec: dict) -> str:
        title = rec["title"]
        prose = rec["prose"]
        scores: dict[str, int] = {}
        for level in BLOOM_LEVELS:
            # Title matches count double since titles state the core request
            title_hits = sum(len(pat.findall(title)) for pat in self._patterns[level])
            prose_hits = sum(len(pat.findall(prose)) for pat in self._patterns[level])
            scores[level] = 2 * title_hits + prose_hits
        best_score = max(scores.values())
        if best_score == 0:
            return self.fallback
        # Break ties toward higher-order Bloom's levels (conservative computing rubric)
        for level in reversed(BLOOM_LEVELS):
            if scores[level] == best_score:
                return level
        return self.fallback

    def predict(self, X):
        return np.array([self._predict_one(rec) for rec in X])


def build_feature_union(
    use_tfidf: bool,
    include_domain: bool,
    domain_weight: float = 1.0,
    ngram_range: tuple[int, int] = (1, 1),
    min_df: int = 2,
    repeat_title: int = 2,
) -> FeatureUnion:
    """Build a leak-free FeatureUnion where scalers/vectorizers fit only on train folds."""
    vectorizer = (
        TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            min_df=min_df,
            ngram_range=ngram_range,
            sublinear_tf=True,
        )
        if use_tfidf
        else CountVectorizer(
            lowercase=True,
            stop_words="english",
            min_df=min_df,
            ngram_range=ngram_range,
        )
    )
    transformers = [
        (
            "text",
            Pipeline(
                [
                    ("extract", TitleProseTextExtractor(repeat_title=repeat_title)),
                    ("vec", vectorizer),
                ]
            ),
        )
    ]
    if include_domain:
        transformers.append(
            (
                "domain",
                Pipeline(
                    [
                        ("extract", DomainFeatureExtractor()),
                        # clip=True keeps unseen test values in [0, 1] for Naive Bayes
                        ("scale", MinMaxScaler(feature_range=(0.0, 1.0), clip=True)),
                        ("sparse", DenseToSparse(weight=domain_weight)),
                    ]
                ),
            )
        )
    return FeatureUnion(transformers)


def build_model_suite() -> list[tuple[str, str, BaseEstimator]]:
    """Return (model_id, display_name, estimator) for the Learning Analytics benchmark."""
    return [
        ("majority", "Majority Baseline", MajorityBaseline()),
        ("acm_keywords", "ACM Verb-Keyword Baseline", AcmVerbKeywordBaseline()),
        (
            "mnb_plain",
            "Multinomial NB (Unigrams)",
            Pipeline(
                [
                    ("features", build_feature_union(use_tfidf=False, include_domain=False)),
                    ("clf", MultinomialNB(alpha=1.0)),
                ]
            ),
        ),
        (
            "mnb_domain",
            "Multinomial NB (+Domain Cues)",
            Pipeline(
                [
                    (
                        "features",
                        build_feature_union(
                            use_tfidf=False, include_domain=True, domain_weight=2.0
                        ),
                    ),
                    ("clf", MultinomialNB(alpha=1.0)),
                ]
            ),
        ),
        (
            "cnb_plain",
            "Complement NB (Unigrams)",
            Pipeline(
                [
                    ("features", build_feature_union(use_tfidf=True, include_domain=False)),
                    ("clf", ComplementNB(alpha=1.0)),
                ]
            ),
        ),
        (
            "cnb_domain",
            "Complement NB (+Domain Cues)",
            Pipeline(
                [
                    (
                        "features",
                        build_feature_union(
                            use_tfidf=True, include_domain=True, domain_weight=1.5
                        ),
                    ),
                    ("clf", ComplementNB(alpha=1.0)),
                ]
            ),
        ),
        (
            "dt_domain",
            "Decision Tree (+Domain Cues)",
            Pipeline(
                [
                    (
                        "features",
                        build_feature_union(
                            use_tfidf=True, include_domain=True, domain_weight=1.0
                        ),
                    ),
                    (
                        "clf",
                        DecisionTreeClassifier(
                            max_depth=6,
                            min_samples_leaf=5,
                            class_weight="balanced",
                            random_state=42,
                        ),
                    ),
                ]
            ),
        ),
        (
            "svm_plain",
            "Linear SVM (Unigrams)",
            Pipeline(
                [
                    ("features", build_feature_union(use_tfidf=True, include_domain=False)),
                    (
                        "clf",
                        LinearSVC(
                            C=0.5,
                            class_weight="balanced",
                            random_state=42,
                            max_iter=5000,
                        ),
                    ),
                ]
            ),
        ),
        (
            "svm_domain",
            "Linear SVM (+Domain Cues)",
            Pipeline(
                [
                    (
                        "features",
                        build_feature_union(
                            use_tfidf=True, include_domain=True, domain_weight=1.0
                        ),
                    ),
                    (
                        "clf",
                        LinearSVC(
                            C=0.5,
                            class_weight="balanced",
                            random_state=42,
                            max_iter=5000,
                        ),
                    ),
                ]
            ),
        ),
    ]


def compute_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    acc = float(accuracy_score(y_true, y_pred))
    macro_f1 = float(f1_score(y_true, y_pred, labels=list(BLOOM_LEVELS), average="macro", zero_division=0))
    weighted_f1 = float(
        f1_score(y_true, y_pred, labels=list(BLOOM_LEVELS), average="weighted", zero_division=0)
    )
    prec, rec, f1s, sup = precision_recall_fscore_support(
        y_true, y_pred, labels=list(BLOOM_LEVELS), zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=list(BLOOM_LEVELS))
    per_class = {}
    for idx, level in enumerate(BLOOM_LEVELS):
        per_class[level] = {
            "precision": float(prec[idx]),
            "recall": float(rec[idx]),
            "f1": float(f1s[idx]),
            "support": int(sup[idx]),
        }
    return {
        "accuracy": acc,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "macro_precision": float(np.mean(prec)),
        "macro_recall": float(np.mean(rec)),
        "per_class": per_class,
        "confusion_matrix": cm.tolist(),
    }


def extract_top_features(fitted_pipeline: Pipeline, top_k: int = 8) -> dict[str, list[tuple[str, float]]]:
    """Inspect top positive weights per Bloom's level for linear/NB pipelines."""
    features_union = fitted_pipeline.named_steps["features"]
    clf = fitted_pipeline.named_steps["clf"]
    text_vec = features_union.transformer_list[0][1].named_steps["vec"]
    feature_names = list(text_vec.get_feature_names_out())
    if len(features_union.transformer_list) > 1:
        feature_names.extend([f"[cue] {name}" for name in DOMAIN_FEATURE_NAMES])

    if hasattr(clf, "coef_"):
        weights = clf.coef_
        classes = list(clf.classes_)
    elif hasattr(clf, "feature_log_prob_"):
        weights = clf.feature_log_prob_
        classes = list(clf.classes_)
    else:
        return {}

    top_by_class: dict[str, list[tuple[str, float]]] = {}
    for idx, level in enumerate(classes):
        row = weights[idx]
        order = np.argsort(row)[::-1][:top_k]
        top_by_class[str(level)] = [
            (feature_names[j], round(float(row[j]), 4)) for j in order
        ]
    return top_by_class


def run_benchmark(root: Path, output_dir: Path) -> dict:
    train_records = load_labeled_cohorts(root, TRAIN_YEARS)
    test_records = load_labeled_cohorts(root, TEST_YEARS)
    y_train = [rec["bloom_level"] for rec in train_records]
    y_test = [rec["bloom_level"] for rec in test_records]

    # Identify core Nov 1-7, 2026 questions for targeted error inspection
    with (root / "results" / "question_labels.csv").open(encoding="utf-8", newline="") as f:
        core_ids = {row["question_id"] for row in csv.DictReader(f)}

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    splits = list(skf.split(np.zeros(len(train_records)), y_train))

    suite = build_model_suite()
    benchmark_rows = []
    per_class_rows = []
    model_results = {}
    fitted_models = {}
    holdout_preds = {}

    for model_id, display_name, estimator in suite:
        # 1. Stratified 5-fold CV on 2021-2025 (out-of-fold predictions + fold SD)
        oof_preds = [""] * len(train_records)
        fold_accs = []
        fold_macro_f1s = []
        for tr_idx, va_idx in splits:
            fold_est = clone(estimator)
            X_tr = [train_records[i] for i in tr_idx]
            y_tr = [y_train[i] for i in tr_idx]
            X_va = [train_records[i] for i in va_idx]
            y_va = [y_train[i] for i in va_idx]
            fold_est.fit(X_tr, y_tr)
            preds_va = list(fold_est.predict(X_va))
            for i, p in zip(va_idx, preds_va):
                oof_preds[i] = str(p)
            fold_accs.append(float(accuracy_score(y_va, preds_va)))
            fold_macro_f1s.append(
                float(f1_score(y_va, preds_va, labels=list(BLOOM_LEVELS), average="macro", zero_division=0))
            )

        cv_metrics = compute_metrics(y_train, oof_preds)
        cv_metrics["fold_accuracy_mean"] = float(np.mean(fold_accs))
        cv_metrics["fold_accuracy_std"] = float(np.std(fold_accs, ddof=1))
        cv_metrics["fold_macro_f1_mean"] = float(np.mean(fold_macro_f1s))
        cv_metrics["fold_macro_f1_std"] = float(np.std(fold_macro_f1s, ddof=1))

        # 2. Full 2021-2025 -> unseen 2026 temporal holdout
        final_est = clone(estimator)
        final_est.fit(train_records, y_train)
        preds_2026 = [str(p) for p in final_est.predict(test_records)]
        holdout_metrics = compute_metrics(y_test, preds_2026)

        fitted_models[model_id] = final_est
        holdout_preds[model_id] = preds_2026
        model_results[model_id] = {
            "display_name": display_name,
            "cv_2021_2025": cv_metrics,
            "holdout_2026": holdout_metrics,
        }

        for split_label, metrics in (
            ("cv_5fold_2021_2025", cv_metrics),
            ("holdout_2026", holdout_metrics),
        ):
            benchmark_rows.append(
                {
                    "model_id": model_id,
                    "model": display_name,
                    "split": split_label,
                    "accuracy": f"{metrics['accuracy']:.4f}",
                    "macro_f1": f"{metrics['macro_f1']:.4f}",
                    "weighted_f1": f"{metrics['weighted_f1']:.4f}",
                    "macro_precision": f"{metrics['macro_precision']:.4f}",
                    "macro_recall": f"{metrics['macro_recall']:.4f}",
                    "cv_acc_std": (
                        f"{metrics['fold_accuracy_std']:.4f}"
                        if "fold_accuracy_std" in metrics
                        else ""
                    ),
                    "cv_macro_f1_std": (
                        f"{metrics['fold_macro_f1_std']:.4f}"
                        if "fold_macro_f1_std" in metrics
                        else ""
                    ),
                }
            )
            for level in BLOOM_LEVELS:
                pc = metrics["per_class"][level]
                per_class_rows.append(
                    {
                        "model_id": model_id,
                        "model": display_name,
                        "split": split_label,
                        "bloom_level": level,
                        "precision": f"{pc['precision']:.4f}",
                        "recall": f"{pc['recall']:.4f}",
                        "f1": f"{pc['f1']:.4f}",
                        "support": pc["support"],
                    }
                )

    # Select best model strictly using CV macro-F1 on 2021-2025 (no peeking at 2026!)
    best_model_id = max(
        model_results,
        key=lambda mid: (
            model_results[mid]["cv_2021_2025"]["macro_f1"],
            model_results[mid]["cv_2021_2025"]["accuracy"],
        ),
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    # Write benchmark summary CSV
    with (output_dir / "classifier_benchmark.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(benchmark_rows[0].keys()))
        writer.writeheader()
        writer.writerows(benchmark_rows)

    # Write per-class precision/recall/F1 CSV
    with (output_dir / "classifier_per_class.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(per_class_rows[0].keys()))
        writer.writeheader()
        writer.writerows(per_class_rows)

    # Write 2026 holdout predictions for error analysis
    best_preds_2026 = holdout_preds[best_model_id]
    with (output_dir / "classifier_predictions_2026.csv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "question_id",
                "in_core_nov1_7",
                "title",
                "true_level",
                "predicted_level",
                "correct",
            ]
        )
        for rec, pred in zip(test_records, best_preds_2026):
            writer.writerow(
                [
                    rec["question_id"],
                    "true" if rec["question_id"] in core_ids else "false",
                    rec["title"],
                    rec["bloom_level"],
                    pred,
                    "true" if rec["bloom_level"] == pred else "false",
                ]
            )

    # Compute core 49-question accuracy for best model
    core_pairs = [
        (rec["bloom_level"], pred)
        for rec, pred in zip(test_records, best_preds_2026)
        if rec["question_id"] in core_ids
    ]
    core_metrics = compute_metrics([a for a, _ in core_pairs], [b for _, b in core_pairs])

    top_features = {}
    if isinstance(fitted_models[best_model_id], Pipeline):
        top_features = extract_top_features(fitted_models[best_model_id], top_k=8)

    summary = {
        "train_years": list(TRAIN_YEARS),
        "test_years": list(TEST_YEARS),
        "n_train": len(train_records),
        "n_test": len(test_records),
        "n_total": len(train_records) + len(test_records),
        "train_class_counts": {lvl: y_train.count(lvl) for lvl in BLOOM_LEVELS},
        "test_class_counts": {lvl: y_test.count(lvl) for lvl in BLOOM_LEVELS},
        "best_model_selected_by_cv_macro_f1": best_model_id,
        "best_model_name": model_results[best_model_id]["display_name"],
        "best_model_core_49_metrics": core_metrics,
        "top_features_best_model": top_features,
        "models": model_results,
    }

    (output_dir / "classifier_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    draw_classifier_figure(summary, output_dir / "bloom_classifier_eval.png")
    return summary


def draw_classifier_figure(summary: dict, output_path: Path) -> None:
    """Plot benchmark comparison (left) and 2026 holdout confusion matrix (right)."""
    model_order = [
        "majority",
        "acm_keywords",
        "mnb_plain",
        "mnb_domain",
        "cnb_plain",
        "cnb_domain",
        "dt_domain",
        "svm_plain",
        "svm_domain",
    ]
    models = summary["models"]
    best_id = summary["best_model_selected_by_cv_macro_f1"]
    best_name = summary["best_model_name"]

    labels = [models[mid]["display_name"] for mid in model_order]
    cv_acc = [100.0 * models[mid]["cv_2021_2025"]["accuracy"] for mid in model_order]
    ho_acc = [100.0 * models[mid]["holdout_2026"]["accuracy"] for mid in model_order]
    cv_f1 = [100.0 * models[mid]["cv_2021_2025"]["macro_f1"] for mid in model_order]
    ho_f1 = [100.0 * models[mid]["holdout_2026"]["macro_f1"] for mid in model_order]

    fig, (ax_bar, ax_cm) = plt.subplots(
        1, 2, figsize=(16.2, 8.2), gridspec_kw={"width_ratios": [1.18, 1.0]}
    )
    fig.patch.set_facecolor("white")
    fig.subplots_adjust(top=0.74, bottom=0.16, left=0.195, right=0.955, wspace=0.34)

    fig.text(
        0.04,
        0.94,
        "Automated Bloom’s Taxonomy Classification Benchmark (Stack Overflow python, n = 901)",
        fontsize=17.0,
        weight="bold",
        color=DARK_TEXT,
    )
    fig.text(
        0.04,
        0.892,
        "Title & prose unigrams + min-max-normalized domain cues (no leakage)  ·  Stratified 5-fold CV (2021–2025, n=749) vs. unseen 2026 holdout (n=152)",
        fontsize=10.3,
        color=SUBTLE_TEXT,
    )

    # --- Left panel: grouped horizontal bars for Accuracy & Macro-F1 ---
    y_pos = np.arange(len(model_order))
    h = 0.20

    ax_bar.barh(y_pos - 1.5 * h, cv_acc, height=h, color="#0284c7", label="5-Fold CV Accuracy (2021–2025)")
    ax_bar.barh(y_pos - 0.5 * h, ho_acc, height=h, color="#38bdf8", label="Temporal Holdout Accuracy (2026)")
    ax_bar.barh(y_pos + 0.5 * h, cv_f1, height=h, color="#d97706", label="5-Fold CV Macro-F1 (2021–2025)")
    ax_bar.barh(y_pos + 1.5 * h, ho_f1, height=h, color="#fbbf24", label="Temporal Holdout Macro-F1 (2026)")

    # Highlight the CV-selected best model row
    best_idx = model_order.index(best_id)
    ax_bar.axhspan(best_idx - 0.48, best_idx + 0.48, color="#fef3c7", alpha=0.45, zorder=0)

    for idx, mid in enumerate(model_order):
        ax_bar.text(ho_acc[idx] + 0.8, idx - 0.5 * h, f"{ho_acc[idx]:.1f}%", va="center", fontsize=7.6, color="#0369a1")
        ax_bar.text(ho_f1[idx] + 0.8, idx + 1.5 * h, f"{ho_f1[idx]:.1f}%", va="center", fontsize=7.6, color="#92400e")

    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(labels, fontsize=9.2, color=DARK_TEXT)
    ax_bar.invert_yaxis()
    ax_bar.set_xlim(0, 80)
    ax_bar.set_xlabel("Score (%)", fontsize=10.2, color=DARK_TEXT)
    ax_bar.set_title(
        "A. Model comparison (CV vs. unseen 2026 holdout)",
        fontsize=11.6,
        weight="bold",
        color=DARK_TEXT,
        loc="left",
        pad=42,
    )
    ax_bar.grid(axis="x", linestyle="--", alpha=0.35, color="#94a3b8")
    ax_bar.set_axisbelow(True)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.legend(
        loc="lower left",
        bbox_to_anchor=(0.0, 1.005),
        ncol=2,
        fontsize=8.2,
        frameon=False,
        columnspacing=1.1,
        handlelength=1.5,
    )

    # --- Right panel: 2026 holdout confusion matrix for CV-selected best model ---
    cm = np.asarray(models[best_id]["holdout_2026"]["confusion_matrix"], dtype=int)
    row_sums = cm.sum(axis=1, keepdims=True)
    cm_norm = np.divide(cm, np.maximum(row_sums, 1))

    im = ax_cm.imshow(cm_norm, cmap="Blues", vmin=0.0, vmax=1.0, aspect="equal")
    short_names = ["Rem.", "Und.", "App.", "Ana.", "Eval.", "Cre."]
    ax_cm.set_xticks(range(len(BLOOM_LEVELS)))
    ax_cm.set_yticks(range(len(BLOOM_LEVELS)))
    ax_cm.set_xticklabels(short_names, fontsize=9.5, color=DARK_TEXT)
    ax_cm.set_yticklabels(
        [f"{lvl} ({int(row_sums[i, 0])})" for i, lvl in enumerate(BLOOM_LEVELS)],
        fontsize=9.2,
        color=DARK_TEXT,
    )
    ax_cm.set_xlabel("Predicted Bloom’s level", fontsize=10.2, color=DARK_TEXT)
    ax_cm.set_ylabel("Verified manual label (2026 count)", fontsize=10.2, color=DARK_TEXT)

    best_ho_acc = 100.0 * models[best_id]["holdout_2026"]["accuracy"]
    best_ho_f1 = 100.0 * models[best_id]["holdout_2026"]["macro_f1"]
    ax_cm.set_title(
        f"B. Unseen 2026 confusion matrix (n = 152)\n"
        f"{best_name}: Acc {best_ho_acc:.1f}%, Macro-F1 {best_ho_f1:.1f}%",
        fontsize=10.6,
        weight="bold",
        color=DARK_TEXT,
        loc="left",
        pad=14,
    )

    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            count = cm[i, j]
            pct = 100.0 * cm_norm[i, j]
            color = "white" if cm_norm[i, j] >= 0.55 else DARK_TEXT
            text = f"{count}\n({pct:.0f}%)" if count > 0 else "0"
            ax_cm.text(
                j,
                i,
                text,
                ha="center",
                va="center",
                fontsize=8.6 if count > 0 else 8.0,
                weight="bold" if i == j and count > 0 else "normal",
                color=color if count > 0 else "#94a3b8",
            )

    cbar = fig.colorbar(im, ax=ax_cm, fraction=0.045, pad=0.04)
    cbar.set_label("Row-normalized recall", fontsize=9.2, color=SUBTLE_TEXT)

    fig.text(
        0.04,
        0.035,
        "Model selection uses 2021–2025 5-fold CV Macro-F1 only (highlighted row). "
        "Verified manual labels are kept for all Stack Overflow network figures.",
        fontsize=9.0,
        color=SUBTLE_TEXT,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=220)
    plt.close(fig)


def print_console_report(summary: dict) -> None:
    print(
        f"Dataset: n={summary['n_total']} "
        f"(train 2021-2025: {summary['n_train']}, temporal holdout 2026: {summary['n_test']})"
    )
    print(
        f"Best model by 2021-2025 5-fold CV Macro-F1: "
        f"{summary['best_model_name']} ({summary['best_model_selected_by_cv_macro_f1']})"
    )
    print()
    header = f"{'Model':<32} | {'CV Acc':>7} {'CV MacF1':>8} | {'2026 Acc':>8} {'2026 MacF1':>10}"
    print(header)
    print("-" * len(header))
    for mid, info in summary["models"].items():
        cv = info["cv_2021_2025"]
        ho = info["holdout_2026"]
        star = "*" if mid == summary["best_model_selected_by_cv_macro_f1"] else " "
        print(
            f"{star}{info['display_name']:<31} | "
            f"{100*cv['accuracy']:6.2f}% {100*cv['macro_f1']:7.2f}% | "
            f"{100*ho['accuracy']:7.2f}% {100*ho['macro_f1']:9.2f}%"
        )
    print()
    best_id = summary["best_model_selected_by_cv_macro_f1"]
    print(f"Per-class 2026 holdout metrics ({summary['best_model_name']}):")
    for lvl in BLOOM_LEVELS:
        pc = summary["models"][best_id]["holdout_2026"]["per_class"][lvl]
        print(
            f"  {lvl:<14} P={pc['precision']:.3f}  R={pc['recall']:.3f}  "
            f"F1={pc['f1']:.3f}  n={pc['support']}"
        )
    core = summary["best_model_core_49_metrics"]
    print(
        f"\nCore Nov 1-7, 2026 (n=49) subset: "
        f"Accuracy={100*core['accuracy']:.2f}%, Macro-F1={100*core['macro_f1']:.2f}%"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path("."),
        help="Repository root containing data/ and results/",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("results"),
        help="Destination directory for benchmark CSVs, JSON summary, and figure",
    )
    args = parser.parse_args()
    result = run_benchmark(args.root, args.output_dir)
    print_console_report(result)
