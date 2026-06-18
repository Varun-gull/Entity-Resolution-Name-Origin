"""Streamlit demo for the name-origin entity-resolution prototype."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from src.name_origin.baseline_matcher import score_pair
from src.name_origin.convention_aware_matcher import score_pair_convention_aware
from src.name_origin.convention_detector import detect_convention
from src.name_origin.evaluate_baseline import compute_metrics, read_name_pairs
from src.name_origin.evaluate_convention_aware import evaluate_rows as evaluate_smart_rows


EXAMPLES = {
    "Shared surname false positive": ("John Smith", "Jane Smith"),
    "Initial expansion": ("R. Madhavan", "Ranganathan Madhavan"),
    "Cross-script transliteration": ("Michael Jackson", "Майкл Джексон"),
    "Particle folding": ("Anna van der Berg", "Anna Vanderberg"),
    "Family-name order": ("Xi Jinping", "Jinping Xi"),
    "Nickname normalization": ("Robert Smith", "Bob Smith"),
}
DATASETS = {
    "Synthetic benchmark": Path("data/week2_name_pairs.csv"),
    "Wikidata labels/aliases": Path("data/wikidata_name_pairs.csv"),
    "Cross-script evaluation": Path("data/cross_script_name_pairs.csv"),
}


def baseline_component_table(result) -> list[dict[str, str]]:
    return [
        {"component": "ratio", "score": f"{result.ratio_score:.2f}"},
        {"component": "token sort", "score": f"{result.token_sort_score:.2f}"},
        {"component": "token set", "score": f"{result.token_set_score:.2f}"},
        {"component": "Jaro-Winkler", "score": f"{result.jaro_winkler_score:.2f}"},
        {"component": "Metaphone", "score": f"{result.metaphone_score:.2f}"},
    ]


def metric_row(label: str, rows: list[dict[str, object]]) -> dict[str, str]:
    metrics = compute_metrics(rows)
    return {
        "dataset": label,
        "precision": f"{metrics.precision:.2f}",
        "recall": f"{metrics.recall:.2f}",
        "F1": f"{metrics.f1:.2f}",
        "accuracy": f"{metrics.accuracy:.2f}",
    }


@st.cache_data
def load_metrics() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    baseline_rows = []
    smart_rows = []
    for label, path in DATASETS.items():
        rows = read_name_pairs(path)
        evaluated = evaluate_smart_rows(rows)
        baseline_view = [
            {
                **row,
                "predicted": row["baseline_predicted"],
                "score": row["baseline_score"],
            }
            for row in evaluated
        ]
        baseline_rows.append(metric_row(label, baseline_view))
        smart_rows.append(metric_row(label, evaluated))
    return baseline_rows, smart_rows


def decision_badge(decision: bool) -> str:
    return "Match" if decision else "No match"


def render_detection(name: str, label: str) -> None:
    detection = detect_convention(name)
    with st.container(border=True):
        st.caption(label)
        st.write(f"**Dominant script:** {detection.dominant_script}")
        st.write(f"**Families:** {', '.join(detection.detected_families)}")
        st.write(f"**Needs transliteration:** {'Yes' if detection.needs_transliteration else 'No'}")
        st.write(detection.explanation)


def main() -> None:
    st.set_page_config(page_title="Name-Origin ER Demo", layout="wide")
    st.title("Name-Origin Entity Resolution Demo")
    st.caption(
        "Convention-aware name matching based on name structure. "
        "This demo does not infer nationality, ethnicity, race, identity, or birthplace."
    )

    selected = st.selectbox("Demo example", list(EXAMPLES.keys()))
    default_a, default_b = EXAMPLES[selected]
    col_a, col_b = st.columns(2)
    with col_a:
        name_a = st.text_input("Name A", value=default_a)
    with col_b:
        name_b = st.text_input("Name B", value=default_b)

    baseline = score_pair(name_a, name_b)
    smart = score_pair_convention_aware(name_a, name_b)

    st.subheader("Decision")
    result_col_a, result_col_b = st.columns(2)
    with result_col_a:
        with st.container(border=True):
            st.caption("Origin-blind baseline")
            st.metric(decision_badge(baseline.decision), f"{baseline.score:.2f}")
            st.write(f"Threshold: `{baseline.threshold:.2f}`")
            st.dataframe(baseline_component_table(baseline), hide_index=True, width="stretch")
    with result_col_b:
        with st.container(border=True):
            st.caption("Convention-aware matcher")
            st.metric(decision_badge(smart.decision), f"{smart.score:.2f}")
            st.write(f"Rule: `{smart.rule}`")
            st.write(smart.explanation)
            st.write(f"Baseline was: **{decision_badge(smart.baseline_decision)}** at `{smart.baseline_score:.2f}`")

    st.subheader("Detected Name Structure")
    det_col_a, det_col_b = st.columns(2)
    with det_col_a:
        render_detection(name_a, "Name A")
    with det_col_b:
        render_detection(name_b, "Name B")

    st.subheader("Benchmark Summary")
    baseline_rows, smart_rows = load_metrics()
    metric_col_a, metric_col_b = st.columns(2)
    with metric_col_a:
        st.caption("Baseline")
        st.dataframe(baseline_rows, hide_index=True, width="stretch")
    with metric_col_b:
        st.caption("Convention-aware")
        st.dataframe(smart_rows, hide_index=True, width="stretch")

    st.info(
        "Best demo sequence: shared surname false positive, initial expansion, "
        "cross-script transliteration, then the benchmark summary."
    )


if __name__ == "__main__":
    main()
