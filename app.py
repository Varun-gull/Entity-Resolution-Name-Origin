"""Streamlit demo for the name-origin entity-resolution prototype."""

from __future__ import annotations

import base64
import re
from collections import defaultdict

import jellyfish
from html import escape
from pathlib import Path
from textwrap import dedent
from urllib.parse import quote

import streamlit as st

from src.name_origin.baseline_matcher import normalize_name, score_pair
from src.name_origin.convention_aware_matcher import (
    NICKNAMES,
    explain_score_stages,
    score_pair_convention_aware,
)
from src.name_origin.convention_detector import detect_convention
from src.name_origin.evaluate_baseline import compute_metrics, read_name_pairs
from src.name_origin.evaluate_convention_aware import evaluate_rows as evaluate_smart_rows
from src.name_origin.llm_tiebreaker import LOWER_GRAY_ZONE, UPPER_GRAY_ZONE, review_pair
from src.name_origin.name_frequency_priors import describe_prior


EXAMPLES = {
    "Baseline miss: public nickname": (
        "Robert James Smith",
        "Bob J Smith",
        "Baseline stays low because Bob and Robert look different and one middle name is abbreviated. The origin-aware matcher uses the public nickname table and initial alignment to recover the match.",
    ),
    "Baseline miss: Arabic cross-script": (
        "Omar Sharif",
        "عمر الشريف",
        "Baseline cannot compare the Latin and Arabic scripts well. The origin-aware matcher checks a transliteration alias and recovers the match.",
    ),
    "Baseline miss: Slavic patronymic initials": (
        "Sergei Ivanovich Petrov",
        "S. I. Petrov",
        "Baseline misses the abbreviated form. The origin-aware matcher aligns the given name, patronymic initial, and surname.",
    ),
    "Baseline miss: Middle Eastern structure": (
        "Omar ibn al Khattab",
        "Umar b. Khattab",
        "Baseline stays under the match cutoff because the words look different. The origin-aware matcher folds ibn/b. and the al particle, then recovers the match.",
    ),
    "Baseline miss: South Indian initials": (
        "C. V. Raman",
        "Chandrasekhara Venkata Raman",
        "Baseline under-scores because two name parts are initials. The origin-aware matcher treats C. and V. as initials for the fuller given-name parts.",
    ),
    "Cultural awareness examples": (
        "Omar ibn al Khattab",
        "Umar b. Khattab",
        "Shows a collection of cultural/name-origin examples where patronymic markers, initials, romanization variants, and token roles change the score.",
    ),
}
DATASETS = {
    "Week 6 scaled synthetic benchmark": Path("data/week6_name_pairs.csv"),
    "Wikidata labels/aliases": Path("data/wikidata_name_pairs.csv"),
    "Cross-script evaluation": Path("data/cross_script_name_pairs.csv"),
}
EVALUATION_CACHE_VERSION = "matcher-safety-2026-07-02"
SURNAME_PARTICLES = {"al", "da", "de", "del", "della", "der", "di", "du", "la", "le", "van", "von"}
PATRONYMIC_MARKERS = {"bin", "ibn", "bint", "bt"}
NICKNAME_PAIRS = NICKNAMES
CULTURAL_AWARENESS_EXAMPLES = [
    (
        "Middle Eastern: patronymic marker plus particle",
        "Omar ibn al Khattab",
        "Umar b. Khattab",
        True,
        "The matcher folds ibn and b. as the same patronymic marker, treats al as a surname particle, and raises the pair across the cutoff.",
    ),
    (
        "Arabic cross-script: public transliteration",
        "Omar Sharif",
        "عمر الشريف",
        True,
        "The matcher uses a transliteration alias instead of comparing Arabic and Latin characters directly.",
    ),
    (
        "Arabic cross-script: literary name",
        "Naguib Mahfouz",
        "نجيب محفوظ",
        True,
        "The matcher recognizes the public cross-script alias and recovers the match that the baseline misses.",
    ),
    (
        "South Indian: two initials expanded",
        "C. V. Raman",
        "Chandrasekhara Venkata Raman",
        True,
        "The matcher treats C. and V. as initials for longer name parts, then checks that Raman still lines up.",
    ),
    (
        "South Indian: abbreviated given-name chain",
        "P. V. Sindhu",
        "Pusarla Venkata Sindhu",
        True,
        "The matcher expands the two initials before comparing the shared final name.",
    ),
    (
        "Slavic: patronymic initials",
        "Sergei Ivanovich Petrov",
        "S. I. Petrov",
        True,
        "The matcher reads S. I. as initials for the given name and patronymic middle name.",
    ),
    (
        "Asian cross-script: romanized Chinese label",
        "Narendra Modi",
        "纳伦德拉·莫迪",
        True,
        "The matcher uses a cross-script alias so the same public name can match across scripts.",
    ),
    (
        "Spanish: compound surname explained",
        "Lucia Moreno Castro",
        "Lucia M. Castro",
        True,
        "The matcher identifies the compound-surname initial and adds a structural explanation even though the baseline already sees a match.",
    ),
]
CULTURAL_AWARENESS_SCENARIO = "Cultural awareness examples"


def apply_theme() -> None:
    # Kept in its own <style> element: @import is only honoured before other rules.
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&display=swap');
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <style>
        :root {
            --ink: #0f172a;
            --muted: #64748b;
            --panel: #ffffff;
            --panel-strong: #f8fafc;
            --line: #d8e1ec;
            --primary: #55c7f7;
            --primary-strong: #0ea5e9;
            --primary-soft: #e9f8ff;
            --gold: #b7791f;
            --gold-soft: #fff7e6;
            --green: #059669;
            --green-soft: #ecfdf5;
            --red: #dc2626;
            --red-soft: #fef2f2;
            --violet: #6d5bd0;
            --violet-soft: #f0edff;
            --cyan: #0891b2;
            --cyan-soft: #e7f8fc;
            --surface-soft: #f8fafc;
            --mono: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, monospace;
        }
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(85, 199, 247, 0.14), transparent 30rem),
                radial-gradient(circle at top right, rgba(15, 23, 42, 0.08), transparent 28rem),
                linear-gradient(180deg, #edf2f7 0%, #e5ebf1 48%, #f7fafc 100%);
            color: var(--ink);
        }
        [data-testid="stHeader"] {
            display: none;
        }
        /* The injected <style> blocks render as zero-height containers that still take a
           flex row, which pushed the nav off the top of the page. Drop them from the flow
           entirely — a <style> still applies from inside a display:none subtree. */
        div[data-testid="stElementContainer"]:has(> div[data-testid="stMarkdown"] style) {
            display: none;
        }
        .block-container {
            padding-top: 0;
            padding-bottom: 2.4rem;
            max-width: none;
            padding-left: 2.1rem;
            padding-right: 2.1rem;
        }
        h1, h2, h3 {
            letter-spacing: 0;
        }
        .top-nav {
            align-items: center;
            background: #151922;
            border-radius: 0;
            box-shadow: 0 12px 30px rgba(15, 23, 42, 0.18);
            color: #f8fafc;
            display: grid;
            grid-template-columns: auto 1fr;
            gap: 18px;
            width: 100vw;
            position: relative;
            left: 50%;
            margin-left: -50vw;
            margin-right: -50vw;
            margin-top: 0;
            margin-bottom: 28px;
            padding: 16px clamp(18px, 4vw, 64px) 8px;
        }
        .nav-brand {
            align-items: center;
            display: inline-flex;
            gap: 10px;
            min-width: 210px;
            text-decoration: none !important;
            cursor: pointer;
        }
        .nav-brand:hover .nav-title {
            color: #75d7ff;
        }
        .nav-logo {
            align-items: center;
            background: transparent;
            display: inline-flex;
            flex-shrink: 0;
            height: 52px;
            justify-content: center;
            width: 52px;
        }
        .nav-logo img {
            display: block;
            height: 100%;
            object-fit: contain;
            width: 100%;
        }
        .nav-title {
            color: #f8fafc;
            font-size: 1.05rem;
            font-weight: 900;
        }
        .nav-links {
            display: flex;
            gap: 18px;
            justify-content: center;
        }
        .nav-link {
            border-radius: 999px;
            color: #cbd5e1 !important;
            font-size: 1.08rem;
            font-weight: 850;
            padding: 11px 26px;
            text-decoration: none !important;
        }
        .nav-link:hover {
            color: #ffffff !important;
            text-decoration: none !important;
        }
        .nav-link.active {
            background: #75d7ff;
            color: #07111f !important;
        }
        .nav-actions {
            align-items: center;
            display: flex;
            gap: 8px;
            justify-content: flex-end;
        }
        .nav-pill {
            align-items: center;
            background: #ffffff;
            border-radius: 999px;
            color: #0f172a;
            display: inline-flex;
            font-size: 0.82rem;
            font-weight: 900;
            min-height: 34px;
            padding: 7px 12px;
        }
        .hero {
            background: #ffffff;
            border: 1px solid #e5ebf1;
            border-radius: 28px;
            box-shadow: 0 20px 54px rgba(15, 23, 42, 0.13);
            overflow: hidden;
            padding: 0;
        }
        .hero-topline {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            margin-bottom: 2px;
            padding: 16px 30px 0;
        }
        .brand-mark {
            background: var(--primary-soft);
            border: 1px solid #c8efff;
            border-radius: 12px;
            color: #0369a1;
            font-size: 0.85rem;
            font-weight: 900;
            padding: 8px 10px;
        }
        .status-chip {
            background: var(--primary-soft);
            border: 1px solid #c8efff;
            border-radius: 999px;
            color: #0369a1;
            font-size: 0.78rem;
            font-weight: 800;
            padding: 7px 11px;
            white-space: nowrap;
        }
        .eyebrow {
            color: #55c7f7;
            font-weight: 800;
            font-size: 0.78rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.55rem;
        }
        .hero-title {
            color: #111827;
            font-size: 3.05rem;
            font-weight: 950;
            line-height: 1.08;
            margin-bottom: 0.7rem;
        }
        .hero-copy {
            color: #475569;
            max-width: 820px;
            font-size: 1rem;
            font-weight: 650;
            line-height: 1.55;
            margin: 0;
        }
        .hero-grid {
            display: grid;
            grid-template-columns: minmax(0, 1.6fr) minmax(320px, 0.78fr);
            gap: 18px;
            align-items: center;
            padding: 0 30px 30px;
        }
        .guardrail-card {
            background: #f7fafc;
            border: 1px solid #d8e1ec;
            border-radius: 18px;
            padding: 18px;
        }
        .guardrail-title {
            color: #334155;
            font-size: 0.82rem;
            font-weight: 850;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 8px;
        }
        .guardrail-copy {
            color: #334155;
            font-size: 0.9rem;
            line-height: 1.45;
        }
        .pill-row {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 12px;
        }
        .pill {
            background: #f8fafc;
            border: 1px solid #d8e1ec;
            border-radius: 10px;
            color: #334155 !important;
            font-size: 0.82rem;
            font-weight: 700;
            padding: 7px 11px;
            text-decoration: none !important;
        }
        .pill:hover {
            border-color: #55c7f7;
            color: #0369a1 !important;
            text-decoration: none !important;
        }
        .hero-actions {
            display: flex;
            gap: 10px;
            justify-content: flex-end;
            margin-top: 22px;
        }
        .hero-button {
            border-radius: 14px;
            display: inline-flex;
            font-size: 0.92rem;
            font-weight: 900;
            line-height: 1.2;
            padding: 12px 18px;
            text-decoration: none !important;
            white-space: nowrap;
        }
        .hero-button:hover {
            text-decoration: none !important;
        }
        .hero-button.secondary {
            background: #ffffff;
            border: 1px solid #d8e1ec;
            color: #0f172a !important;
        }
        .hero-button.primary {
            background: #55c7f7;
            border: 1px solid #55c7f7;
            box-shadow: 0 12px 26px rgba(85, 199, 247, 0.28);
            color: #07111f !important;
        }
        .hero-footer {
            align-items: center;
            background: #f8fafc;
            border-top: 1px solid #e5ebf1;
            color: #475569;
            display: flex;
            font-size: 0.86rem;
            font-weight: 850;
            gap: 8px;
            padding: 15px 30px;
        }
        .hero-spark {
            align-items: center;
            background: var(--primary-soft);
            border-radius: 999px;
            color: #0ea5e9;
            display: inline-flex;
            height: 28px;
            justify-content: center;
            width: 28px;
        }
        .demo-flow {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 12px;
            margin-top: 14px;
        }
        .flow-card {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 14px;
            min-height: 136px;
        }
        .dashboard-panel {
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 14px;
        }
        .dashboard-panel.tight {
            padding: 12px;
        }
        .dashboard-panel .section-label:first-child {
            margin-top: 0;
        }
        .flow-index {
            background: var(--cyan-soft);
            border: 1px solid rgba(8, 145, 178, 0.20);
            border-radius: 999px;
            color: #0e7490;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.74rem;
            font-weight: 900;
            height: 25px;
            width: 25px;
            margin-bottom: 10px;
        }
        .flow-title {
            color: var(--ink);
            font-size: 0.94rem;
            font-weight: 850;
            margin-bottom: 5px;
        }
        .flow-copy {
            color: #475569;
            font-size: 0.84rem;
            line-height: 1.42;
        }
        .section-label {
            color: var(--ink);
            font-size: 1rem;
            font-weight: 820;
            letter-spacing: 0.01em;
            margin: 1rem 0 0.55rem;
        }
        .section-subtitle {
            color: var(--muted);
            font-size: 0.92rem;
            margin: -0.3rem 0 0.8rem;
        }
        .decision-card {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 18px;
            min-height: 168px;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.08);
        }
        .decision-card.good {
            border-top: 5px solid var(--green);
        }
        .decision-card.warn {
            border-top: 5px solid var(--gold);
        }
        .decision-card.bad {
            border-top: 5px solid var(--red);
        }
        .card-kicker {
            color: var(--muted);
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 12px;
        }
        .decision-line {
            color: var(--ink);
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 12px;
        }
        .decision-word {
            font-size: 1.65rem;
            font-weight: 850;
            line-height: 1.1;
        }
        .score {
            color: var(--muted);
            font-size: 1.15rem;
            font-weight: 800;
        }
        .explain {
            color: #475569;
            font-size: 0.94rem;
            line-height: 1.5;
            margin-top: 10px;
        }
        .tag {
            display: inline-flex;
            align-items: center;
            background: var(--primary-soft);
            border: 1px solid #c7d7fe;
            border-radius: 999px;
            color: #1d4ed8;
            font-size: 0.8rem;
            font-weight: 800;
            padding: 6px 10px;
            margin-top: 6px;
        }
        .winner {
            background: #eef6ff;
            border: 1px solid #cfe2ff;
            border-radius: 10px;
            color: #173b66;
            font-weight: 760;
            line-height: 1.45;
            padding: 14px 16px;
        }
        .name-chip {
            background: #f8fafc;
            border: 1px solid #d8e1ec;
            border-radius: 14px;
            color: var(--ink);
            font-size: 1.08rem;
            font-weight: 800;
            padding: 13px 15px;
            overflow-wrap: anywhere;
        }
        .mini-card {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 14px;
            min-height: 150px;
        }
        .mini-title {
            color: var(--muted);
            font-size: 0.78rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 8px;
        }
        .mini-value {
            color: var(--ink);
            font-size: 1rem;
            font-weight: 780;
            margin-bottom: 7px;
        }
        .muted {
            color: var(--muted);
            font-size: 0.92rem;
            line-height: 1.45;
        }
        .metric-strip {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 12px;
            margin-top: 12px;
        }
        .metric-tile {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 14px;
            padding: 14px;
        }
        .metric-name {
            color: var(--muted);
            font-size: 0.76rem;
            font-weight: 800;
            text-transform: uppercase;
        }
        .metric-value {
            color: var(--ink);
            font-size: 1.45rem;
            font-weight: 850;
            margin-top: 2px;
        }
        .metric-lift {
            color: var(--green);
            font-size: 0.86rem;
            font-weight: 800;
        }
        .impact-shell {
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 16px;
            margin-top: 12px;
        }
        .impact-kpis {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
            gap: 12px;
            margin-bottom: 14px;
        }
        .impact-kpi {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 14px;
        }
        .impact-kpi-label {
            color: var(--muted);
            font-size: 0.72rem;
            font-weight: 850;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 6px;
        }
        .impact-kpi-value {
            color: var(--ink);
            font-size: 1.52rem;
            font-weight: 900;
            line-height: 1.1;
        }
        .impact-kpi-note {
            color: var(--green);
            font-size: 0.82rem;
            font-weight: 800;
            margin-top: 5px;
        }
        .impact-kpi-note.neutral {
            color: var(--muted);
        }
        .impact-kpi-note.warning {
            color: var(--red);
        }
        .impact-grid {
            display: grid;
            grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.05fr);
            gap: 14px;
            align-items: start;
        }
        .caught-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 10px;
            margin-bottom: 14px;
        }
        .caught-card {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 12px;
        }
        .caught-title {
            color: var(--ink);
            font-size: 0.9rem;
            font-weight: 900;
            line-height: 1.35;
        }
        .caught-note {
            color: var(--muted);
            font-size: 0.8rem;
            line-height: 1.4;
            margin-top: 6px;
        }
        .visual-panel {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 15px;
        }
        .visual-title {
            color: var(--ink);
            font-size: 0.98rem;
            font-weight: 850;
            margin-bottom: 4px;
        }
        .visual-subtitle {
            color: var(--muted);
            font-size: 0.84rem;
            line-height: 1.4;
            margin-bottom: 14px;
        }
        .metric-bar-row {
            margin-bottom: 13px;
        }
        .metric-bar-label {
            color: #334155;
            display: flex;
            justify-content: space-between;
            font-size: 0.82rem;
            font-weight: 800;
            margin-bottom: 6px;
        }
        .bar-track {
            background: #edf2f7;
            border: 1px solid #d8e1ec;
            border-radius: 999px;
            height: 12px;
            overflow: hidden;
            position: relative;
        }
        .bar-fill {
            border-radius: 999px;
            height: 100%;
        }
        .bar-fill.baseline {
            background: linear-gradient(90deg, #94a3b8, #cbd5e1);
        }
        .bar-fill.smart {
            background: linear-gradient(90deg, #2563eb, #059669);
        }
        .bar-pair {
            display: grid;
            gap: 5px;
        }
        .lift-row {
            display: grid;
            grid-template-columns: minmax(110px, 0.62fr) minmax(0, 1fr) 52px;
            gap: 9px;
            align-items: center;
            margin-bottom: 10px;
        }
        .lift-name {
            color: #334155;
            font-size: 0.8rem;
            font-weight: 780;
            overflow-wrap: anywhere;
        }
        .lift-value {
            color: var(--green);
            font-size: 0.82rem;
            font-weight: 900;
            text-align: right;
        }
        .chart-legend {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 8px;
        }
        .legend-item {
            color: var(--muted);
            font-size: 0.78rem;
            font-weight: 750;
        }
        .legend-swatch {
            border-radius: 999px;
            display: inline-block;
            height: 9px;
            margin-right: 5px;
            width: 18px;
        }
        .convention-band {
            display: grid;
            grid-template-columns: minmax(280px, 0.82fr) minmax(0, 1.18fr);
            gap: 14px;
            align-items: stretch;
            margin-top: 14px;
        }
        .comparison-panel {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 16px;
        }
        .comparison-row {
            border-bottom: 1px solid #e2e8f0;
            padding: 0 0 13px;
            margin-bottom: 13px;
        }
        .comparison-row:last-child {
            border-bottom: 0;
            margin-bottom: 0;
            padding-bottom: 0;
        }
        .comparison-name {
            color: var(--ink);
            font-size: 0.95rem;
            font-weight: 850;
            margin-bottom: 5px;
        }
        .comparison-copy {
            color: #475569;
            font-size: 0.88rem;
            line-height: 1.45;
        }
        .convention-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px;
        }
        .convention-card {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 14px;
            min-height: 142px;
        }
        .convention-title {
            color: var(--ink);
            font-size: 0.94rem;
            font-weight: 850;
            margin-bottom: 6px;
        }
        .convention-example {
            color: #1d4ed8;
            font-size: 0.82rem;
            font-weight: 800;
            margin-bottom: 8px;
            overflow-wrap: anywhere;
        }
        .convention-action {
            color: #475569;
            font-size: 0.86rem;
            line-height: 1.43;
        }
        .method-steps {
            background: #f8fafc;
            border: 1px solid var(--line);
            border-radius: 10px;
            margin-top: 12px;
            padding: 14px;
        }
        .method-step {
            display: grid;
            grid-template-columns: 28px 1fr;
            gap: 10px;
            padding: 8px 0;
            border-bottom: 1px solid #e2e8f0;
        }
        .method-step:last-child {
            border-bottom: 0;
            padding-bottom: 0;
        }
        .method-step:first-child {
            padding-top: 0;
        }
        .method-dot {
            background: var(--primary-soft);
            border: 1px solid #c7d7fe;
            border-radius: 999px;
            color: #1d4ed8;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.76rem;
            font-weight: 850;
            height: 26px;
            width: 26px;
        }
        .method-step-title {
            color: var(--ink);
            font-size: 0.9rem;
            font-weight: 820;
            line-height: 1.3;
        }
        .method-step-body {
            color: #475569;
            font-size: 0.84rem;
            line-height: 1.42;
            margin-top: 3px;
        }
        .score-story {
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid var(--line);
            border-radius: 10px;
            display: grid;
            gap: 12px;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            margin: 12px 0;
            padding: 14px;
        }
        .score-story-card {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 13px;
        }
        .score-story-label {
            color: var(--muted);
            font-size: 0.72rem;
            font-weight: 850;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 5px;
        }
        .score-story-value {
            color: var(--ink);
            font-size: 1.32rem;
            font-weight: 900;
            line-height: 1.15;
        }
        .score-story-note {
            color: #475569;
            font-size: 0.82rem;
            font-weight: 700;
            line-height: 1.4;
            margin-top: 6px;
        }
        .model-narrative {
            background: #f8fafc;
            border: 1px solid var(--line);
            border-radius: 10px;
            color: #334155;
            font-size: 0.9rem;
            line-height: 1.52;
            margin: 12px 0;
            padding: 14px 16px;
        }
        .model-narrative strong {
            color: var(--ink);
        }
        .case-hero {
            background: #ffffff;
            border: 1px solid #d8e1ec;
            border-top: 5px solid #55c7f7;
            border-radius: 28px;
            box-shadow: 0 22px 55px rgba(15, 23, 42, 0.10);
            color: #0f172a;
            overflow: hidden;
            padding: 30px;
            position: relative;
        }
        .case-hero::after {
            content: "";
            display: none;
        }
        .case-hero > * {
            position: relative;
            z-index: 1;
        }
        .case-kicker {
            color: #0891b2;
            font-size: 0.78rem;
            font-weight: 900;
            letter-spacing: 0.08em;
            margin-bottom: 8px;
            text-transform: uppercase;
        }
        .case-title {
            color: #0f172a;
            font-size: clamp(2rem, 4vw, 3.25rem);
            font-weight: 950;
            line-height: 1.05;
            max-width: 980px;
        }
        .case-copy {
            color: #475569;
            font-size: 0.98rem;
            font-weight: 650;
            line-height: 1.4;
            margin-top: 10px;
            max-width: 920px;
        }
        .case-name-strip {
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            gap: 14px;
            align-items: center;
            margin-top: 22px;
        }
        .case-name-card {
            background: #f8fafc;
            border: 1px solid #dbe5f0;
            border-radius: 18px;
            padding: 14px;
        }
        .case-name-label {
            color: #64748b;
            font-size: 0.72rem;
            font-weight: 900;
            letter-spacing: 0.07em;
            text-transform: uppercase;
        }
        .case-name-value {
            color: #0f172a;
            font-size: 1.38rem;
            font-weight: 950;
            margin-top: 4px;
            overflow-wrap: anywhere;
        }
        .case-link-pill {
            background: #75d7ff;
            border-radius: 999px;
            color: #07111f;
            font-size: 0.76rem;
            font-weight: 950;
            padding: 8px 12px;
            text-align: center;
            white-space: nowrap;
        }
        .case-summary-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 12px;
            margin-top: 14px;
        }
        .case-summary-tile {
            background: #f8fafc;
            border: 1px solid #dbe5f0;
            border-radius: 14px;
            padding: 10px 12px;
        }
        .case-summary-label {
            color: #64748b;
            font-size: 0.7rem;
            font-weight: 900;
            letter-spacing: 0.06em;
            text-transform: uppercase;
        }
        .case-summary-value {
            color: #0f172a;
            font-size: 1rem;
            font-weight: 950;
            margin-top: 4px;
        }
        .case-board {
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            gap: 18px;
            margin-top: 18px;
        }
        .case-pane {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 22px;
            box-shadow: 0 16px 42px rgba(15, 23, 42, 0.08);
            overflow: hidden;
        }
        .case-pane.baseline-pane {
            border-top: 4px solid var(--gold);
        }
        .case-pane.aware-pane {
            border-top: 4px solid var(--green);
        }
        .case-pane-header {
            background: #ffffff;
            border-bottom: 1px solid #e2e8f0;
            padding: 18px;
        }
        .case-pane-title {
            color: var(--ink);
            font-size: 1.16rem;
            font-weight: 950;
        }
        .case-pane-subtitle {
            color: #64748b;
            font-size: 0.86rem;
            line-height: 1.45;
            margin-top: 5px;
        }
        .case-decision-row {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 9px;
            padding: 14px 18px 0;
        }
        .case-decision-tile {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 11px;
        }
        .case-decision-label {
            color: #64748b;
            font-size: 0.66rem;
            font-weight: 900;
            letter-spacing: 0.06em;
            text-transform: uppercase;
        }
        .case-decision-value {
            color: #0f172a;
            font-size: 1.12rem;
            font-weight: 950;
            margin-top: 3px;
        }
        .case-flow {
            padding: 16px 18px 18px;
        }
        .case-flow-node {
            align-items: start;
            display: grid;
            grid-template-columns: 34px 1fr;
            gap: 12px;
            position: relative;
        }
        .case-flow-node + .case-flow-node {
            margin-top: 12px;
        }
        .case-flow-node:not(:last-child)::after {
            background: #cbd5e1;
            content: "";
            height: 18px;
            left: 16px;
            position: absolute;
            top: 35px;
            width: 2px;
        }
        .case-node-dot {
            align-items: center;
            background: #eef6ff;
            border: 1px solid #cfe2ff;
            border-radius: 999px;
            color: #1d4ed8;
            display: inline-flex;
            font-size: 0.76rem;
            font-weight: 950;
            height: 34px;
            justify-content: center;
            width: 34px;
        }
        .aware-pane .case-node-dot {
            background: #ecfdf5;
            border-color: #bbf7d0;
            color: #047857;
        }
        .baseline-pane .case-node-dot {
            background: #fff7e6;
            border-color: #f6d595;
            color: #92400e;
        }
        .case-node-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 12px;
        }
        .case-node-title {
            color: #0f172a;
            font-size: 0.92rem;
            font-weight: 950;
            line-height: 1.3;
        }
        .case-node-copy {
            color: #475569;
            font-size: 0.83rem;
            line-height: 1.42;
            margin-top: 5px;
        }
        .case-token-row {
            display: flex;
            flex-wrap: wrap;
            gap: 7px;
            margin-top: 9px;
        }
        .case-token {
            background: #eef6ff;
            border: 1px solid #cfe2ff;
            border-radius: 999px;
            color: #173b66;
            font-size: 0.76rem;
            font-weight: 850;
            padding: 5px 8px;
        }
        .case-token.warn {
            background: #fff7e6;
            border-color: #f6d595;
            color: #92400e;
        }
        .case-token.good {
            background: #ecfdf5;
            border-color: #bbf7d0;
            color: #047857;
        }
        .case-component-grid {
            display: grid;
            gap: 7px;
            margin-top: 9px;
        }
        .case-component {
            display: grid;
            grid-template-columns: 98px 1fr 42px;
            gap: 8px;
            align-items: center;
        }
        .case-component-name {
            color: #475569;
            font-size: 0.72rem;
            font-weight: 850;
        }
        .case-component-track {
            background: #edf2f7;
            border: 1px solid #d8e1ec;
            border-radius: 999px;
            height: 9px;
            overflow: hidden;
        }
        .case-component-fill {
            background: linear-gradient(90deg, #f59e0b, #64748b);
            border-radius: 999px;
            height: 100%;
        }
        .aware-pane .case-component-fill {
            background: linear-gradient(90deg, #2563eb, #059669);
        }
        .case-component-value {
            color: #0f172a;
            font-size: 0.76rem;
            font-weight: 950;
            text-align: right;
        }
        .case-graph {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 12px 18px;
            padding: 16px 18px 18px;
            position: relative;
        }
        .graph-node {
            background: #ffffff;
            border: 1px solid #dbe5f0;
            border-radius: 14px;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
            min-height: 112px;
            padding: 13px;
            position: relative;
            z-index: 2;
        }
        .graph-node.span {
            grid-column: 1 / -1;
        }
        .graph-node.alert {
            border-color: #f6d595;
            background: #fffaf0;
        }
        .graph-node.good {
            border-color: #bbf7d0;
            background: #f3fff8;
        }
        .graph-node-title {
            color: #0f172a;
            font-size: 0.9rem;
            font-weight: 950;
            line-height: 1.3;
        }
        .graph-node-copy {
            color: #475569;
            font-size: 0.82rem;
            line-height: 1.42;
            margin-top: 5px;
        }
        .graph-edge {
            align-items: center;
            display: grid;
            grid-column: 1 / -1;
            grid-template-columns: 1fr auto 1fr;
            gap: 10px;
            min-height: 34px;
            position: relative;
            z-index: 1;
        }
        .graph-edge::before,
        .graph-edge::after {
            background: linear-gradient(90deg, transparent, #94a3b8);
            content: "";
            height: 2px;
        }
        .graph-edge::after {
            background: linear-gradient(90deg, #94a3b8, transparent);
        }
        .graph-edge-label {
            background: #0f172a;
            border-radius: 999px;
            color: #f8fafc;
            font-size: 0.72rem;
            font-weight: 900;
            line-height: 1.2;
            padding: 7px 10px;
            text-align: center;
            white-space: normal;
        }
        .aware-pane .graph-edge-label {
            background: #047857;
        }
        .baseline-pane .graph-edge-label {
            background: #92400e;
        }
        .graph-converge {
            display: grid;
            grid-column: 1 / -1;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            gap: 12px;
        }
        .graph-node.final {
            border-width: 2px;
        }
        .graph-node.final.bad {
            border-color: #f59e0b;
        }
        .graph-node.final.good {
            border-color: #10b981;
        }
        .graph-node.final.guard {
            border-color: #ef4444;
            background: #fff7f7;
        }
        .case-insight {
            background: #f8fafc;
            border: 1px solid #d8e1ec;
            border-radius: 16px;
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            gap: 14px;
            margin-top: 18px;
            padding: 16px;
        }
        .case-insight-title {
            color: #0f172a;
            font-size: 0.98rem;
            font-weight: 950;
            margin-bottom: 5px;
        }
        .case-insight-copy {
            color: #475569;
            font-size: 0.86rem;
            line-height: 1.45;
        }
        .case-final-banner {
            background: linear-gradient(90deg, #ecfdf5, #e9f8ff);
            border: 1px solid #bbf7d0;
            border-radius: 16px;
            color: #064e3b;
            font-size: 1rem;
            font-weight: 900;
            line-height: 1.45;
            margin-top: 18px;
            padding: 16px;
        }
        .origin-tree-shell {
            background: transparent;
            border: 0;
            border-radius: 0;
            box-shadow: none;
            margin-top: 24px;
            overflow: hidden;
            padding: 0;
        }
        .case-action-button div[data-testid="stButton"] > button {
            background: #55c7f7;
            border: 0;
            border-radius: 999px;
            color: #07111f;
            font-weight: 950;
            min-height: 44px;
            box-shadow: 0 12px 28px rgba(85, 199, 247, 0.24);
        }
        .case-action-button div[data-testid="stButton"] > button:hover {
            background: #38bdf8;
            color: #07111f;
        }
        div[data-testid="stButton"] > button {
            background: #ffffff;
            border: 1px solid #c7d4e3;
            border-radius: 999px;
            color: #0f172a;
            font-weight: 900;
            min-height: 42px;
        }
        div[data-testid="stButton"] > button:hover {
            background: #e0f2fe;
            border-color: #55c7f7;
            color: #07111f;
        }
        .origin-tree-header {
            align-items: start;
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto;
            gap: 14px;
            margin-bottom: 18px;
        }
        .origin-tree-title {
            color: #0f172a;
            font-size: 1.3rem;
            font-weight: 950;
            line-height: 1.2;
        }
        .origin-tree-subtitle {
            color: #64748b;
            font-size: 0.9rem;
            font-weight: 650;
            line-height: 1.45;
            margin-top: 5px;
            max-width: 820px;
        }
        .origin-tree-badge {
            background: #ecfdf5;
            border: 1px solid #bbf7d0;
            border-radius: 999px;
            color: #047857;
            font-size: 0.78rem;
            font-weight: 950;
            padding: 9px 12px;
            white-space: nowrap;
        }
        .origin-tree {
            display: grid;
            gap: 0;
            justify-items: center;
        }
        .origin-tree-level {
            display: grid;
            gap: 12px;
            justify-content: center;
            width: 100%;
        }
        .origin-tree-level.two {
            grid-template-columns: repeat(2, minmax(220px, 1fr));
        }
        .origin-tree-level.three {
            grid-template-columns: repeat(3, minmax(180px, 1fr));
        }
        .origin-tree-node {
            background: #ffffff;
            border: 1px solid #d8e1ec;
            border-radius: 16px;
            box-shadow: 0 10px 26px rgba(15, 23, 42, 0.07);
            min-height: 110px;
            padding: 15px;
            width: 100%;
        }
        .origin-tree-node.primary {
            background: linear-gradient(135deg, #eff6ff, #ffffff);
            border-color: #bfdbfe;
        }
        .origin-tree-node.signal {
            background: #f8fafc;
        }
        .origin-tree-node.evidence {
            background: #f3fff8;
            border-color: #bbf7d0;
        }
        .origin-tree-node.final {
            background: linear-gradient(135deg, #ecfdf5, #e9f8ff);
            border-color: #86efac;
            max-width: 760px;
        }
        .origin-tree-label {
            color: #64748b;
            font-size: 0.68rem;
            font-weight: 950;
            letter-spacing: 0.07em;
            text-transform: uppercase;
        }
        .origin-tree-value {
            color: #0f172a;
            font-size: 1rem;
            font-weight: 950;
            line-height: 1.25;
            margin-top: 5px;
        }
        .origin-tree-copy {
            color: #475569;
            font-size: 0.84rem;
            font-weight: 650;
            line-height: 1.45;
            margin-top: 7px;
        }
        .origin-tree-arrow {
            color: #64748b;
            font-size: 1.4rem;
            font-weight: 950;
            line-height: 1;
            padding: 9px 0;
        }
        .origin-evidence-row {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 10px;
        }
        .origin-evidence-chip {
            background: #eef6ff;
            border: 1px solid #cfe2ff;
            border-radius: 999px;
            color: #1d4ed8;
            font-size: 0.74rem;
            font-weight: 900;
            padding: 6px 9px;
        }
        .step-panel-body {
            padding: 16px 18px 20px;
        }
        .step-node-tree {
            background: #ffffff;
            border: 1px solid #e3ebf4;
            border-radius: 24px;
            box-shadow: 0 22px 50px rgba(15, 23, 42, 0.10);
            display: grid;
            gap: 0;
            padding: 18px 18px 18px;
            position: relative;
        }
        .step-node-tree::before {
            background: #e5e7eb;
            border-radius: 999px;
            bottom: 46px;
            content: "";
            left: 39px;
            position: absolute;
            top: 46px;
            width: 3px;
        }
        .step-node {
            align-items: start;
            background: transparent;
            border: 1px solid transparent;
            border-radius: 20px;
            color: #475569;
            display: grid;
            gap: 12px;
            grid-template-columns: 44px 1fr;
            min-height: 88px;
            padding: 10px 12px;
            position: relative;
            text-align: left;
            z-index: 1;
        }
        .step-node + .step-node {
            margin-top: 2px;
        }
        .step-node.active.baseline {
            background: #fffaf0;
            border-color: #f59e0b;
            box-shadow: 0 18px 36px rgba(245, 158, 11, 0.15);
            color: #78350f;
        }
        .step-node.active.aware {
            background: #ecfdf5;
            border-color: #10b981;
            box-shadow: 0 18px 36px rgba(16, 185, 129, 0.15);
            color: #064e3b;
        }
        .step-node.done .step-node-number {
            background: #0f172a;
            border-color: #0f172a;
            color: #ffffff;
        }
        .step-node.pending .step-node-number {
            background: #f3f4f6;
            border-color: #d1d5db;
            color: #6b7280;
        }
        .step-node-number {
            align-items: center;
            background: #ffffff;
            border: 2px solid #0f172a;
            border-radius: 999px;
            box-shadow: 0 0 0 4px #ffffff;
            color: #0f172a;
            display: inline-flex;
            font-size: 0.78rem;
            font-weight: 950;
            height: 30px;
            justify-content: center;
            margin-top: 2px;
            width: 30px;
        }
        .step-node.active.baseline .step-node-number {
            background: #f59e0b;
            border-color: #111827;
            color: #111827;
        }
        .step-node.active.aware .step-node-number {
            background: #10b981;
            border-color: #064e3b;
            color: #ffffff;
        }
        .step-node-meta {
            color: #94a3b8;
            font-size: 0.66rem;
            font-weight: 950;
            letter-spacing: 0.06em;
            line-height: 1;
            margin-bottom: 4px;
            text-transform: uppercase;
        }
        .step-node-label {
            color: #0f172a;
            font-size: 1rem;
            font-weight: 950;
            line-height: 1.2;
        }
        .step-status {
            border-radius: 999px;
            display: inline-flex;
            font-size: 0.62rem;
            font-weight: 900;
            line-height: 1;
            margin-top: 6px;
            padding: 4px 7px;
        }
        .step-status.in-progress {
            background: #eef6ff;
            color: #1d4ed8;
        }
        .step-status.completed {
            background: #dcfce7;
            color: #047857;
        }
        .step-status.pending {
            background: #f3f4f6;
            color: #6b7280;
        }
        .step-node-copy {
            color: #475569;
            display: none;
            font-size: 0.88rem;
            font-weight: 750;
            line-height: 1.35;
            margin-top: 5px;
        }
        .step-node.active .step-node-copy {
            display: block;
        }
        .step-evidence {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            display: none;
            margin-top: 12px;
            padding: 10px;
        }
        .step-node.active .step-evidence {
            display: block;
        }
        .step-node.active.baseline .step-evidence {
            background: #fffbeb;
            border-color: #fde68a;
        }
        .step-node.active.aware .step-evidence {
            background: #ecfdf5;
            border-color: #bbf7d0;
        }
        .step-evidence-title {
            display: none;
            color: #64748b;
            font-size: 0.68rem;
            font-weight: 950;
            letter-spacing: 0.07em;
            text-transform: uppercase;
        }
        .step-evidence-copy {
            color: #0f172a;
            font-size: 0.86rem;
            font-weight: 800;
            line-height: 1.2;
            margin-top: 5px;
        }
        .step-next-hint {
            color: #64748b;
            font-size: 0.72rem;
            font-weight: 850;
            margin-top: 7px;
        }
        /* ── How It Works · graph workspace ───────────────────────────── */
        .gw-shell {
            /* every colour below is a site token, re-lit for a white canvas */
            --gw-canvas: #ffffff;
            --gw-grid: #dbe4f0;
            --gw-line: #d8e1ec;
            --gw-ink: #0f172a;
            --gw-mute: #64748b;
            --gw-faint: #94a3b8;
            --gw-steel: #64748b;
            --gw-steel-soft: #f1f5f9;
            --gw-given: #0284c7;
            --gw-given-soft: #e9f8ff;
            --gw-marker: #6d5bd0;
            --gw-marker-soft: #f0edff;
            --gw-family: #b7791f;
            --gw-family-soft: #fff7e6;
            --gw-particle: #e11d48;
            --gw-particle-soft: #fff1f2;
            --gw-yes: #059669;
            --gw-yes-soft: #ecfdf5;
            --gw-no: #b45309;
            --gw-no-soft: #fff7e6;
            --gw-mono: 'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, monospace;
            background: linear-gradient(180deg, #ffffff 0%, #f7fafd 100%);
            border: 1px solid #cfd8e3;
            border-radius: 24px;
            box-shadow: 0 24px 56px rgba(15, 23, 42, 0.10);
            color: var(--gw-ink);
            overflow: hidden;
            padding: 20px;
        }

        /* ── top bar: name · control · name ─────────────────────────── */
        .gw-pair {
            background: linear-gradient(180deg, #ffffff, #f8fbfd);
            border: 1px solid var(--gw-line);
            border-radius: 18px;
            min-height: 92px;
            padding: 14px 18px;
        }
        .gw-pair.b { text-align: right; }
        .gw-pair-label {
            color: var(--gw-faint);
            font-family: var(--gw-mono);
            font-size: 0.66rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            text-transform: uppercase;
        }
        .gw-pair-value {
            color: var(--gw-ink);
            font-family: var(--gw-mono);
            font-size: clamp(1.05rem, 1.6vw, 1.5rem);
            font-weight: 700;
            letter-spacing: -0.01em;
            margin-top: 6px;
            overflow-wrap: anywhere;
        }
        .gw-console {
            padding: 4px 0 6px;
            text-align: center;
        }
        .gw-console-step {
            color: var(--gw-given);
            font-family: var(--gw-mono);
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.18em;
        }
        .gw-console-title {
            color: var(--gw-ink);
            font-size: 1.28rem;
            font-weight: 950;
            letter-spacing: -0.01em;
            line-height: 1.15;
            margin: 4px 0 10px;
        }
        .gw-rail {
            display: flex;
            gap: 6px;
            justify-content: center;
            margin-top: 12px;
        }
        .gw-rail i {
            background: #cbd8e8;
            border-radius: 99px;
            display: block;
            height: 4px;
            transition: background 240ms ease, width 240ms ease;
            width: 18px;
        }
        .gw-rail i.on { background: #0f172a; }
        .gw-rail i.now { background: #0ea5e9; width: 34px; }

        .st-key-case_previous_step button,
        .st-key-case_next_step button,
        .st-key-case_reset_step button {
            border-radius: 11px;
            font-size: 0.84rem;
            font-weight: 800;
        }
        .st-key-case_next_step button {
            background: #0f172a;
            border-color: #0f172a;
            color: #f8fbff;
        }
        .st-key-case_next_step button:hover {
            background: #1d3350;
            border-color: #1d3350;
            color: #ffffff;
        }

        /* ── narration: one column per lane, aligned to the lanes below ── */
        .gw-narrate {
            border-bottom: 1px solid var(--gw-line);
            display: grid;
            gap: 16px;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            margin-bottom: 16px;
            padding-bottom: 16px;
        }
        .gw-say {
            align-items: baseline;
            display: flex;
            gap: 10px;
        }
        .gw-say.both { grid-column: 1 / -1; }
        .gw-say-tag {
            border-radius: 99px;
            font-family: var(--gw-mono);
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            padding: 5px 10px;
            text-transform: uppercase;
            white-space: nowrap;
        }
        .gw-say.base .gw-say-tag { background: var(--gw-steel-soft); color: var(--gw-steel); }
        .gw-say.aware .gw-say-tag { background: var(--gw-given-soft); color: var(--gw-given); }
        .gw-say.both .gw-say-tag { background: var(--gw-marker-soft); color: var(--gw-marker); }
        .gw-say-copy {
            color: var(--gw-ink);
            font-size: clamp(0.98rem, 1.2vw, 1.2rem);
            font-weight: 800;
            line-height: 1.4;
        }
        /* mono spaces its periods for alignment, which reads as "0 . 82" mid-sentence */
        .gw-say-copy b {
            color: #0b2540;
            font-weight: 950;
        }

        /* ── lanes ──────────────────────────────────────────────────── */
        .gw-lanes {
            display: grid;
            gap: 16px;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        }
        .gw-lane {
            border: 1px solid var(--gw-line);
            border-radius: 20px;
            padding: 14px 16px 4px;
        }
        .gw-lane.base {
            background:
                radial-gradient(circle at 1px 1px, var(--gw-grid) 1px, transparent 0),
                linear-gradient(180deg, #fbfcfe, #f6f8fb);
            background-size: 24px 24px, auto;
        }
        .gw-lane.aware {
            background:
                radial-gradient(circle at 1px 1px, var(--gw-grid) 1px, transparent 0),
                linear-gradient(180deg, #ffffff, #f6fcff);
            background-size: 24px 24px, auto;
        }
        .gw-lane-head {
            align-items: center;
            border-bottom: 1px solid var(--gw-line);
            display: grid;
            gap: 12px;
            grid-template-columns: minmax(0, 1fr) auto;
            padding-bottom: 12px;
        }
        .gw-lane-eyebrow {
            color: var(--gw-faint);
            font-family: var(--gw-mono);
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: 0.18em;
            text-transform: uppercase;
        }
        .gw-lane-title {
            color: var(--gw-ink);
            font-size: 1.3rem;
            font-weight: 950;
            letter-spacing: -0.01em;
            line-height: 1.1;
            margin-top: 3px;
        }
        .gw-verdict {
            border: 1px solid var(--gw-line);
            border-radius: 14px;
            min-width: 112px;
            padding: 8px 12px;
            text-align: right;
        }
        .gw-verdict-score {
            font-family: var(--gw-mono);
            font-size: 1.72rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            line-height: 1;
        }
        .gw-verdict-call {
            font-family: var(--gw-mono);
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            margin-top: 6px;
            text-transform: uppercase;
        }
        .gw-verdict.wait { color: var(--gw-faint); }
        .gw-verdict.wait .gw-verdict-score { color: #cbd5e1; }
        .gw-verdict.no {
            background: var(--gw-no-soft);
            border-color: #f0d3a8;
        }
        .gw-verdict.no .gw-verdict-score,
        .gw-verdict.no .gw-verdict-call { color: var(--gw-no); }
        .gw-verdict.yes {
            background: var(--gw-yes-soft);
            border-color: #a7e8cd;
            box-shadow: 0 0 0 4px rgba(5, 150, 105, 0.08);
        }
        .gw-verdict.yes .gw-verdict-score,
        .gw-verdict.yes .gw-verdict-call { color: var(--gw-yes); }

        .gw-legend {
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            padding: 10px 0 0;
        }
        .gw-legend span {
            align-items: center;
            color: var(--gw-mute);
            display: inline-flex;
            font-family: var(--gw-mono);
            font-size: 0.62rem;
            font-weight: 500;
            gap: 6px;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .gw-legend span::before {
            border-radius: 99px;
            content: "";
            height: 8px;
            width: 8px;
        }
        .gw-legend .given::before { background: var(--gw-given); }
        .gw-legend .initial::before { background: var(--gw-marker); }
        .gw-legend .marker::before { background: var(--gw-marker); }
        .gw-legend .particle::before { background: var(--gw-particle); }
        .gw-legend .family::before { background: var(--gw-family); }
        .gw-legend .text::before { background: var(--gw-steel); }

        /* ── canvas ─────────────────────────────────────────────────── */
        .gw-canvas {
            height: 820px;
            position: relative;
        }
        .gw-wires {
            height: 100%;
            left: 0;
            pointer-events: none;
            position: absolute;
            top: 0;
            width: 100%;
            z-index: 1;
        }
        .gw-wire {
            fill: none;
            opacity: 0;
            stroke: #c3d0e2;
            stroke-linecap: round;
            stroke-width: 1.6;
            transition: opacity 320ms ease;
            vector-effect: non-scaling-stroke;
        }
        .gw-wire.on {
            animation: gw-draw 620ms ease-out both;
            opacity: 0.75;
        }
        .gw-wire.live {
            animation: gw-draw 620ms ease-out both, gw-flow 1.5s linear infinite 620ms;
            opacity: 1;
            stroke-dasharray: 5 7;
            stroke-width: 2.4;
        }
        .gw-lane.base .gw-wire.live { stroke: var(--gw-steel); }
        .gw-lane.aware .gw-wire.live { stroke: var(--gw-given); }
        .gw-wire.given { stroke: var(--gw-given); }
        .gw-wire.initial { stroke: var(--gw-marker); }
        .gw-wire.marker { stroke: var(--gw-marker); }
        .gw-wire.family { stroke: var(--gw-family); }
        .gw-wire.bond {
            opacity: 0;
            stroke-width: 2.6;
        }
        .gw-wire.bond.on {
            animation: gw-draw 760ms ease-out both;
            opacity: 1;
        }
        .gw-wire.lift {
            stroke-dasharray: none;
            stroke-width: 2.6;
        }

        .gw-tag {
            background: #ffffff;
            border: 1px solid var(--gw-line);
            border-radius: 99px;
            color: var(--gw-mute);
            font-family: var(--gw-mono);
            font-size: 0.62rem;
            font-weight: 500;
            letter-spacing: 0.06em;
            opacity: 0;
            padding: 3px 8px;
            position: absolute;
            transform: translate(-50%, -50%);
            transition: opacity 320ms ease 240ms;
            white-space: nowrap;
            z-index: 2;
        }
        .gw-tag.on { opacity: 1; }

        /* ── nodes ──────────────────────────────────────────────────── */
        .gw-node {
            position: absolute;
            transform: translate(-50%, -50%);
            z-index: 3;
        }
        .gw-orb {
            align-items: center;
            background: #ffffff;
            border: 2px solid #cbd5e1;
            border-radius: 99px;
            box-shadow: 0 10px 22px rgba(15, 23, 42, 0.09);
            color: var(--gw-ink);
            display: flex;
            flex-direction: column;
            font-family: var(--gw-mono);
            height: 88px;
            justify-content: center;
            line-height: 1.12;
            padding: 8px;
            text-align: center;
            transition: transform 260ms cubic-bezier(.2,.8,.2,1), border-color 260ms ease,
                box-shadow 260ms ease, background 260ms ease;
            width: 88px;
        }
        .gw-node.name .gw-orb {
            height: 112px;
            padding: 10px;
            width: 112px;
        }
        .gw-node.tok .gw-orb {
            font-size: 0.72rem;
            height: 62px;
            width: 62px;
        }
        .gw-node.hub .gw-orb {
            font-size: 0.84rem;
            height: 106px;
            width: 106px;
        }
        .gw-node.score .gw-orb {
            height: 100px;
            width: 100px;
        }
        .gw-orb-cap {
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: -0.01em;
            overflow-wrap: break-word;
            word-break: normal;
        }
        /* Long name parts have to shrink to stay inside their circle. */
        .gw-node.tok.long .gw-orb-cap {
            font-size: 0.58rem;
            letter-spacing: -0.03em;
        }
        .gw-node.tok.longer .gw-orb-cap {
            font-size: 0.48rem;
            letter-spacing: -0.04em;
            overflow-wrap: anywhere;
        }
        .gw-node.name .gw-orb-cap {
            font-size: 0.76rem;
            font-weight: 700;
            overflow-wrap: anywhere;
        }
        .gw-node.hub .gw-orb-cap { font-size: 0.92rem; }
        .gw-orb-num {
            font-size: 1.6rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.03em;
        }
        .gw-orb-sub {
            color: var(--gw-faint);
            font-size: 0.55rem;
            font-weight: 500;
            letter-spacing: 0.14em;
            margin-top: 5px;
            text-transform: uppercase;
        }

        /* node states — pending nodes stay as faint scaffolding */
        .gw-node.pending {
            opacity: 0.5;
            pointer-events: none;
        }
        .gw-node.pending .gw-cap,
        .gw-node.pending .gw-readout,
        .gw-node.pending .gw-delta { display: none; }
        .gw-node.done { opacity: 1; }
        .gw-node.done .gw-orb { animation: gw-pop 520ms cubic-bezier(.2,.8,.2,1) both; }
        .gw-node.now { opacity: 1; }
        .gw-node.now .gw-orb {
            animation: gw-pop 520ms cubic-bezier(.2,.8,.2,1) both;
            transform: scale(1.05);
        }
        .gw-node:hover { z-index: 9; }
        .gw-node:hover .gw-orb {
            box-shadow: 0 16px 32px rgba(15, 23, 42, 0.16);
            transform: scale(1.08);
        }

        /* role colouring */
        .gw-node.steel .gw-orb { border-color: #b6c3d6; color: #475569; }
        .gw-node.given .gw-orb { background: var(--gw-given-soft); border-color: var(--gw-given); color: #075985; }
        .gw-node.initial .gw-orb { background: var(--gw-marker-soft); border-color: var(--gw-marker); color: #4c3d9e; }
        .gw-node.marker .gw-orb { background: var(--gw-marker-soft); border-color: var(--gw-marker); color: #4c3d9e; }
        .gw-node.family .gw-orb { background: var(--gw-family-soft); border-color: var(--gw-family); color: #8a5a10; }
        .gw-node.particle .gw-orb { background: var(--gw-particle-soft); border-color: var(--gw-particle); color: #a5163a; }
        .gw-node.steel.now .gw-orb { box-shadow: 0 0 0 6px rgba(100, 116, 139, 0.12), 0 10px 22px rgba(15, 23, 42, 0.10); }
        .gw-node.given.now .gw-orb { box-shadow: 0 0 0 6px rgba(2, 132, 199, 0.14), 0 10px 22px rgba(15, 23, 42, 0.10); }
        .gw-node.initial.now .gw-orb { box-shadow: 0 0 0 6px rgba(109, 91, 208, 0.14), 0 10px 22px rgba(15, 23, 42, 0.10); }
        .gw-node.marker.now .gw-orb { box-shadow: 0 0 0 6px rgba(109, 91, 208, 0.14), 0 10px 22px rgba(15, 23, 42, 0.10); }
        .gw-node.family.now .gw-orb { box-shadow: 0 0 0 6px rgba(183, 121, 31, 0.14), 0 10px 22px rgba(15, 23, 42, 0.10); }
        .gw-node.particle.now .gw-orb { box-shadow: 0 0 0 6px rgba(225, 29, 72, 0.12), 0 10px 22px rgba(15, 23, 42, 0.10); }
        .gw-node.yes .gw-orb {
            background: var(--gw-yes-soft);
            border-color: var(--gw-yes);
            box-shadow: 0 0 0 7px rgba(5, 150, 105, 0.12), 0 14px 30px rgba(15, 23, 42, 0.12);
            color: #046c4e;
        }
        .gw-node.no .gw-orb {
            background: var(--gw-no-soft);
            border-color: #d99b4a;
            color: var(--gw-no);
        }
        .gw-node.ghost .gw-orb {
            background: transparent;
            border: 1.5px dashed #c3d0e2;
            box-shadow: none;
            color: var(--gw-faint);
        }
        .gw-node.ghost .gw-orb-cap { font-size: 1.3rem; font-weight: 400; }
        /* last, so it beats the tone colours: scaffolding shows the graph's shape, never the answer */
        .gw-shell .gw-node.pending .gw-orb {
            background: transparent;
            border-color: #e3eaf4;
            box-shadow: none;
        }
        .gw-shell .gw-node.pending .gw-orb * { color: transparent; }

        /* caption under an orb */
        .gw-cap {
            color: var(--gw-faint);
            font-family: var(--gw-mono);
            font-size: 0.58rem;
            font-weight: 700;
            left: 50%;
            letter-spacing: 0.1em;
            position: absolute;
            text-align: center;
            text-transform: uppercase;
            top: calc(100% + 7px);
            transform: translateX(-50%);
            white-space: nowrap;
        }
        .gw-node.given .gw-cap { color: var(--gw-given); }
        .gw-node.initial .gw-cap { color: var(--gw-marker); }
        .gw-node.marker .gw-cap { color: var(--gw-marker); }
        .gw-node.family .gw-cap { color: var(--gw-family); }
        .gw-node.particle .gw-cap { color: var(--gw-particle); }

        /* ── evidence card docked beside a hub ──────────────────────── */
        .gw-readout {
            background: #ffffff;
            border: 1px solid var(--gw-line);
            border-radius: 14px;
            box-shadow: 0 12px 28px rgba(15, 23, 42, 0.10);
            left: calc(100% + 16px);
            padding: 12px 14px;
            position: absolute;
            top: 50%;
            transform: translateY(-50%);
            width: 232px;
        }
        .gw-node.now .gw-readout {
            border-color: #b9cadd;
            box-shadow: 0 16px 34px rgba(15, 23, 42, 0.14);
        }
        .gw-readout-title {
            border-bottom: 1px solid #eef3f8;
            color: var(--gw-mute);
            font-family: var(--gw-mono);
            font-size: 0.6rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            padding-bottom: 7px;
            text-transform: uppercase;
        }
        .gw-meter {
            align-items: center;
            display: grid;
            gap: 8px;
            grid-template-columns: 52px 1fr 28px;
            margin-top: 7px;
        }
        .gw-meter-key {
            color: var(--gw-mute);
            font-family: var(--gw-mono);
            font-size: 0.62rem;
            letter-spacing: 0.02em;
        }
        .gw-meter-track {
            background: #eaf0f7;
            border-radius: 99px;
            height: 6px;
            overflow: hidden;
        }
        .gw-meter-fill {
            animation: gw-fill 720ms cubic-bezier(.2,.8,.2,1) both;
            background: var(--gw-steel);
            border-radius: 99px;
            height: 100%;
        }
        .gw-meter-val {
            color: var(--gw-ink);
            font-family: var(--gw-mono);
            font-size: 0.68rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            text-align: right;
        }
        .gw-fact-why {
            font-family: var(--gw-mono);
            font-size: 0.58rem;
            font-weight: 500;
            line-height: 1.3;
            margin-top: 2px;
            opacity: 0.78;
        }
        .gw-fact {
            align-items: flex-start;
            border-radius: 8px;
            color: var(--gw-ink);
            display: flex;
            font-family: var(--gw-mono);
            font-size: 0.7rem;
            font-weight: 500;
            gap: 8px;
            line-height: 1.3;
            margin-top: 7px;
            padding: 5px 8px;
        }
        .gw-fact::before {
            border-radius: 99px;
            content: "";
            flex: 0 0 auto;
            height: 7px;
            margin-top: 4px;
            width: 7px;
        }
        .gw-fact.given { background: var(--gw-given-soft); color: #075985; }
        .gw-fact.given::before { background: var(--gw-given); }
        .gw-fact.initial { background: var(--gw-marker-soft); color: #4c3d9e; }
        .gw-fact.initial::before { background: var(--gw-marker); }
        .gw-fact.marker { background: var(--gw-marker-soft); color: #4c3d9e; }
        .gw-fact.marker::before { background: var(--gw-marker); }
        .gw-fact.family { background: var(--gw-family-soft); color: #8a5a10; }
        .gw-fact.family::before { background: var(--gw-family); }
        .gw-fact.particle { background: var(--gw-particle-soft); color: #a5163a; }
        .gw-fact.particle::before { background: var(--gw-particle); }
        .gw-fact.steel { background: var(--gw-steel-soft); color: var(--gw-mute); }
        .gw-fact.steel::before { background: #b6c3d6; }

        /* ── score ledger: what the score was, and the one reason it moved ──── */
        .gw-ledger {
            background: #ffffff;
            border: 1px solid var(--gw-line);
            border-radius: 14px;
            box-shadow: 0 12px 28px rgba(15, 23, 42, 0.10);
            opacity: 0;
            padding: 11px 13px 10px;
            position: absolute;
            transition: opacity 340ms ease;
            width: 228px;
            z-index: 4;
        }
        .gw-ledger.on { opacity: 1; }
        .gw-ledger-title {
            border-bottom: 1px solid #eef3f8;
            color: var(--gw-mute);
            display: block;
            font-family: var(--gw-mono);
            font-size: 0.6rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            padding-bottom: 8px;
            text-transform: uppercase;
        }
        .gw-step {
            display: grid;
            gap: 9px;
            grid-template-columns: 38px minmax(0, 1fr);
            padding-top: 10px;
        }
        .gw-step-score {
            color: var(--gw-mute);
            font-family: var(--gw-mono);
            font-size: 0.78rem;
            font-weight: 800;
            font-variant-numeric: tabular-nums;
            letter-spacing: -0.02em;
        }
        .gw-step.up .gw-step-score { color: var(--gw-yes); }
        .gw-step-why {
            color: var(--gw-ink);
            font-size: 0.72rem;
            font-weight: 600;
            line-height: 1.3;
        }
        .gw-step-out {
            color: var(--gw-faint);
            font-family: var(--gw-mono);
            font-size: 0.58rem;
            font-weight: 600;
            letter-spacing: 0.01em;
            margin-top: 2px;
        }
        .gw-step.up .gw-step-out { color: var(--gw-yes); }
        .gw-ledger-foot {
            align-items: baseline;
            border-top: 1px solid #eef3f8;
            display: flex;
            justify-content: space-between;
            margin-top: 11px;
            padding-top: 8px;
        }
        .gw-ledger-foot-key {
            color: var(--gw-faint);
            font-family: var(--gw-mono);
            font-size: 0.55rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
        }
        .gw-ledger-foot-val {
            color: var(--gw-ink);
            font-family: var(--gw-mono);
            font-size: 0.78rem;
            font-weight: 800;
            font-variant-numeric: tabular-nums;
        }
        .gw-ledger.aware .gw-ledger-foot-val { color: var(--gw-yes); }
        /* footnote under a readout's meters */
        .gw-readout-note {
            color: var(--gw-faint);
            font-family: var(--gw-mono);
            font-size: 0.55rem;
            font-weight: 600;
            margin-top: 6px;
        }


        .gw-delta {
            background: var(--gw-yes-soft);
            border: 1px solid #a7e8cd;
            border-radius: 99px;
            color: var(--gw-yes);
            font-family: var(--gw-mono);
            font-size: 0.68rem;
            font-weight: 700;
            left: 50%;
            padding: 4px 10px;
            position: absolute;
            top: calc(100% + 9px);
            transform: translateX(-50%);
            white-space: nowrap;
        }
        .gw-delta.flat {
            background: var(--gw-steel-soft);
            border-color: #dde5ef;
            color: var(--gw-mute);
        }

        /* hover detail */
        .gw-note {
            background: #0f172a;
            border-radius: 10px;
            bottom: calc(100% + 10px);
            box-shadow: 0 14px 30px rgba(15, 23, 42, 0.28);
            color: #f1f6fd;
            font-size: 0.74rem;
            font-weight: 600;
            left: 50%;
            line-height: 1.35;
            opacity: 0;
            padding: 9px 11px;
            pointer-events: none;
            position: absolute;
            transform: translate(-50%, 4px);
            transition: opacity 180ms ease, transform 180ms ease;
            width: 196px;
            z-index: 12;
        }
        .gw-node:hover .gw-note {
            opacity: 1;
            transform: translate(-50%, 0);
        }

        @keyframes gw-pop {
            0% { opacity: 0; transform: scale(.6); }
            70% { opacity: 1; transform: scale(1.07); }
            100% { opacity: 1; transform: scale(1); }
        }
        @keyframes gw-draw {
            0% { stroke-dasharray: 300; stroke-dashoffset: 300; }
            100% { stroke-dasharray: 300; stroke-dashoffset: 0; }
        }
        @keyframes gw-flow {
            0% { stroke-dashoffset: 0; }
            100% { stroke-dashoffset: -24; }
        }
        @keyframes gw-fill {
            0% { width: 0; }
        }
        @media (prefers-reduced-motion: reduce) {
            .gw-node .gw-orb,
            .gw-wire,
            .gw-meter-fill {
                animation: none !important;
            }
            .gw-node.now .gw-orb { transform: scale(1.05); }
        }
        .model-split {
            display: grid;
            gap: 18px;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        }
        .model-map {
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid #d8e1ec;
            border-radius: 24px;
            box-shadow: 0 20px 48px rgba(15, 23, 42, 0.10);
            overflow: hidden;
            position: relative;
        }
        .model-map.baseline {
            border-top: 5px solid #f59e0b;
        }
        .model-map.aware {
            border-top: 5px solid #10b981;
        }
        .model-map-header {
            align-items: start;
            border-bottom: 1px solid #e3ebf4;
            display: grid;
            gap: 12px;
            grid-template-columns: minmax(0, 1fr) auto;
            padding: 18px;
        }
        .model-tab-label {
            background: #f8fafc;
            border: 1px solid #dbe5f0;
            border-radius: 999px;
            color: #475569;
            display: inline-flex;
            font-size: 0.68rem;
            font-weight: 950;
            letter-spacing: 0.07em;
            margin-bottom: 8px;
            padding: 6px 9px;
            text-transform: uppercase;
        }
        .model-map-title {
            color: #0f172a;
            font-size: 1.28rem;
            font-weight: 950;
            line-height: 1.15;
        }
        .model-map-subtitle {
            color: #64748b;
            font-size: 0.88rem;
            font-weight: 700;
            line-height: 1.4;
            margin-top: 6px;
        }
        .model-outcome {
            text-align: right;
        }
        .model-outcome-score {
            color: #0f172a;
            font-size: 1.8rem;
            font-weight: 950;
            line-height: 1;
        }
        .model-outcome-call {
            border-radius: 999px;
            display: inline-flex;
            font-size: 0.78rem;
            font-weight: 950;
            margin-top: 8px;
            padding: 6px 9px;
        }
        .model-outcome-call.no {
            background: #fff7e6;
            color: #92400e;
        }
        .model-outcome-call.yes {
            background: #ecfdf5;
            color: #047857;
        }
        .model-outcome-call.wait {
            background: #eef6ff;
            color: #1d4ed8;
        }
        .tree-canvas {
            display: grid;
            gap: 14px;
            padding: 18px;
            position: relative;
        }
        .tree-row {
            align-items: stretch;
            display: grid;
            gap: 12px;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            position: relative;
        }
        .tree-row.two {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .tree-node {
            animation: node-rise 800ms cubic-bezier(.2,.8,.2,1) both;
            background: #ffffff;
            border: 1px solid #dbe5f0;
            border-radius: 18px;
            min-height: 118px;
            padding: 14px;
            position: relative;
            z-index: 2;
        }
        .tree-node.pending {
            animation: none;
            filter: grayscale(1);
            opacity: 0.24;
        }
        .tree-node.current {
            animation: node-rise 480ms cubic-bezier(.2,.8,.2,1) both;
            box-shadow: 0 0 0 3px rgba(85, 199, 247, 0.22), 0 20px 42px rgba(15, 23, 42, 0.12);
            transform: translateY(-2px);
        }
        .tree-node.done {
            animation: none;
            opacity: 1;
        }
        .tree-node.signal {
            background: linear-gradient(180deg, #f8fbff, #ffffff);
        }
        .tree-node.good {
            background: #f3fff8;
            border-color: #bbf7d0;
        }
        .tree-node.warn {
            background: #fffaf0;
            border-color: #f6d595;
        }
        .tree-node.final {
            animation: final-pop 1.1s ease-out 900ms both;
            min-height: 104px;
        }
        .tree-node-kicker {
            color: #64748b;
            font-size: 0.65rem;
            font-weight: 950;
            letter-spacing: 0.07em;
            text-transform: uppercase;
        }
        .tree-node-title {
            color: #0f172a;
            font-size: 0.98rem;
            font-weight: 950;
            line-height: 1.2;
            margin-top: 6px;
        }
        .tree-node-copy {
            color: #52677d;
            font-size: 0.8rem;
            font-weight: 750;
            line-height: 1.34;
            margin-top: 7px;
        }
        .token-chip-row {
            display: flex;
            flex-wrap: wrap;
            gap: 7px;
            margin-top: 10px;
        }
        .tree-chip {
            animation: chip-pop 700ms cubic-bezier(.2,.8,.2,1) both;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 900;
            padding: 6px 8px;
        }
        .tree-chip.neutral {
            background: #eef6ff;
            border: 1px solid #cfe2ff;
            color: #1d4ed8;
        }
        .tree-chip.good {
            background: #ecfdf5;
            border: 1px solid #bbf7d0;
            color: #047857;
        }
        .tree-chip.warn {
            background: #fff7e6;
            border: 1px solid #f6d595;
            color: #92400e;
        }
        .score-module {
            background: #f8fafc;
            border: 1px solid #e3ebf4;
            border-radius: 18px;
            padding: 14px;
        }
        .score-row {
            align-items: center;
            display: grid;
            gap: 10px;
            grid-template-columns: 92px 1fr 46px;
        }
        .score-row + .score-row {
            margin-top: 10px;
        }
        .score-name {
            color: #475569;
            font-size: 0.78rem;
            font-weight: 950;
        }
        .score-value {
            color: #0f172a;
            font-size: 0.88rem;
            font-weight: 950;
            text-align: right;
        }
        .score-track-animated {
            background: #e8eef5;
            border-radius: 999px;
            height: 12px;
            overflow: hidden;
        }
        .score-fill-animated {
            animation: score-sweep 900ms ease-out both;
            background: linear-gradient(90deg, #f59e0b, #facc15);
            border-radius: 999px;
            height: 100%;
            width: var(--score-width);
        }
        .aware .score-fill-animated {
            background: linear-gradient(90deg, #2563eb, #10b981);
        }
        .lift-badge {
            background: #ecfdf5;
            border: 1px solid #bbf7d0;
            border-radius: 999px;
            color: #047857;
            display: inline-flex;
            font-size: 0.78rem;
            font-weight: 950;
            margin-top: 10px;
            padding: 7px 10px;
        }
        .lift-badge.pending {
            background: #f8fafc;
            border-color: #dbe5f0;
            color: #64748b;
        }
        .lift-badge.current {
            animation: final-pop 1.2s ease-out both;
        }
        @keyframes node-rise {
            0% { opacity: 0; transform: translateY(16px) scale(.98); }
            100% { opacity: 1; transform: translateY(0) scale(1); }
        }
        @keyframes chip-pop {
            0% { opacity: 0; transform: translateY(8px) scale(.94); }
            100% { opacity: 1; transform: translateY(0) scale(1); }
        }
        @keyframes path-pulse {
            0% { transform: translateX(-40%); opacity: .25; }
            50% { opacity: 1; }
            100% { transform: translateX(40%); opacity: .25; }
        }
        @keyframes score-sweep {
            0% { width: 0; }
            100% { width: var(--score-width); }
        }
        @keyframes final-pop {
            0% { opacity: 0; transform: scale(.96); }
            70% { opacity: 1; transform: scale(1.025); }
            100% { opacity: 1; transform: scale(1); }
        }
        .culture-example-list {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
            margin: 14px 0 22px;
        }
        .culture-example-card {
            background: #ffffff;
            border: 1px solid #d8e1ec;
            border-radius: 10px;
            padding: 15px;
            box-shadow: 0 12px 30px rgba(15, 23, 42, 0.06);
        }
        .culture-example-title {
            color: #0f172a;
            font-size: 0.98rem;
            font-weight: 900;
            line-height: 1.3;
        }
        .culture-example-names {
            color: #1d4ed8;
            font-size: 0.88rem;
            font-weight: 850;
            line-height: 1.35;
            margin-top: 6px;
            overflow-wrap: anywhere;
        }
        .culture-example-scores {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 8px;
            margin-top: 12px;
        }
        .culture-example-score {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 9px;
        }
        .culture-example-label {
            color: #64748b;
            font-size: 0.64rem;
            font-weight: 850;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }
        .culture-example-value {
            color: #0f172a;
            font-size: 0.98rem;
            font-weight: 900;
            margin-top: 2px;
        }
        .culture-example-note {
            color: #475569;
            font-size: 0.84rem;
            line-height: 1.38;
            margin-top: 10px;
        }
        .culture-example-improvement {
            background: #ecfdf5;
            border: 1px solid #bbf7d0;
            border-radius: 8px;
            color: #047857;
            font-size: 0.78rem;
            font-weight: 900;
            line-height: 1.35;
            margin-top: 10px;
            padding: 8px 10px;
        }
        .culture-example-warn {
            color: #b45309;
        }
        /* ── Matcher console ────────────────────────────────────────── */
        .mx-head {
            align-items: baseline;
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            margin-bottom: 10px;
        }
        .mx-head-title {
            color: var(--ink);
            font-size: 1.24rem;
            font-weight: 950;
            letter-spacing: -0.01em;
        }
        .mx-head-note {
            color: var(--muted);
            font-size: 0.86rem;
            font-weight: 700;
        }
        .mx-deck {
            background: linear-gradient(180deg, #ffffff, #f8fbfd);
            border: 1px solid var(--line);
            border-radius: 20px;
            box-shadow: 0 16px 40px rgba(15, 23, 42, 0.08);
            margin-bottom: 18px;
            padding: 16px 18px 6px;
        }
        .mx-eyebrow {
            color: #94a3b8;
            font-family: var(--mono);
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            text-transform: uppercase;
        }
        /* scenario chips */
        .st-key-mx_chips button {
            border-radius: 999px;
        }
        div[class*="st-key-mx_chip_"] button {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 999px;
            color: #334155;
            font-size: 0.8rem;
            font-weight: 800;
            padding: 6px 10px;
            transition: border-color 160ms ease, color 160ms ease, transform 160ms ease;
        }
        div[class*="st-key-mx_chip_"] button:hover {
            border-color: var(--primary-strong);
            color: var(--primary-strong);
            transform: translateY(-1px);
        }
        div[class*="st-key-mx_chip_"] button[kind="primary"] {
            background: #0f172a;
            border-color: #0f172a;
            color: #f8fbff;
        }
        .mx-scale {
            color: #94a3b8;
            display: flex;
            font-family: var(--mono);
            font-size: 0.62rem;
            font-weight: 500;
            justify-content: space-between;
            margin-top: 7px;
        }
        .st-key-mx_swap button {
            border-radius: 999px;
            font-size: 1.05rem;
            font-weight: 800;
            line-height: 1;
        }
        .st-key-mx_swap button:hover {
            border-color: var(--primary-strong);
            color: var(--primary-strong);
        }
        .mx-struct {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin: 8px 0 0;
            min-height: 42px;
            padding-bottom: 16px;
        }
        .mx-struct-chip {
            background: var(--primary-soft);
            border: 1px solid #bfe6f8;
            border-radius: 999px;
            color: #075985;
            font-family: var(--mono);
            font-size: 0.64rem;
            font-weight: 500;
            letter-spacing: 0.02em;
            padding: 3px 9px;
        }
        .mx-struct-chip.script {
            background: #f1f5f9;
            border-color: #dde5ef;
            color: #475569;
        }
        .mx-struct-chip.warn {
            background: var(--gold-soft);
            border-color: #f0d3a8;
            color: #92400e;
        }

        /* ── verdict masthead ───────────────────────────────────────── */
        .mx-verdict {
            border: 1px solid var(--line);
            border-radius: 22px;
            box-shadow: 0 20px 46px rgba(15, 23, 42, 0.09);
            margin-bottom: 18px;
            padding: 20px 24px 24px;
        }
        .mx-verdict.yes {
            background: linear-gradient(180deg, #f4fdf9 0%, #ffffff 46%);
            border-color: #b6e7d3;
        }
        .mx-verdict.no {
            background: linear-gradient(180deg, #fffaf1 0%, #ffffff 46%);
            border-color: #f0d9b6;
        }
        .mx-verdict-head {
            align-items: start;
            display: grid;
            gap: 16px;
            grid-template-columns: minmax(0, 1fr) auto;
            margin-bottom: 22px;
        }
        .mx-verdict-call {
            font-size: clamp(2rem, 3.4vw, 2.9rem);
            font-weight: 950;
            letter-spacing: -0.035em;
            line-height: 1;
            margin-top: 6px;
        }
        .mx-verdict.yes .mx-verdict-call { color: #047857; }
        .mx-verdict.no .mx-verdict-call { color: #b45309; }
        .mx-verdict-why {
            color: #3f5068;
            font-size: 0.95rem;
            font-weight: 750;
            line-height: 1.4;
            margin-top: 9px;
            max-width: 58ch;
        }
        .mx-rule {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 14px;
            padding: 10px 14px;
            text-align: right;
            white-space: nowrap;
        }
        .mx-rule-label {
            color: #94a3b8;
            font-family: var(--mono);
            font-size: 0.6rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }
        .mx-rule-value {
            color: var(--ink);
            font-size: 0.94rem;
            font-weight: 900;
            margin-top: 5px;
        }

        /* the threshold track — one scale, two scores, one cutoff */
        .mx-track { padding-top: 26px; }
        .mx-rail {
            background: #e7edf5;
            border-radius: 999px;
            height: 10px;
            position: relative;
        }
        .mx-cut {
            background: #0f172a;
            border-radius: 2px;
            bottom: -7px;
            position: absolute;
            top: -7px;
            width: 2px;
        }
        .mx-cut-label {
            background: #0f172a;
            border-radius: 999px;
            bottom: calc(100% + 11px);
            color: #ffffff;
            font-family: var(--mono);
            font-size: 0.62rem;
            font-weight: 700;
            left: 50%;
            padding: 3px 8px;
            position: absolute;
            transform: translateX(-50%);
            white-space: nowrap;
        }
        .mx-delta {
            border-radius: 999px;
            bottom: 0;
            position: absolute;
            top: 0;
        }
        .mx-delta.up { background: linear-gradient(90deg, #a7d8ee, var(--green)); }
        .mx-delta.down { background: linear-gradient(90deg, var(--gold), #e9c893); }
        .mx-pip {
            border-radius: 999px;
            height: 22px;
            position: absolute;
            top: 50%;
            transform: translate(-50%, -50%);
            width: 22px;
            z-index: 2;
        }
        .mx-pip.base {
            background: #ffffff;
            border: 3px solid #94a3b8;
        }
        .mx-pip.aware {
            animation: mx-land 620ms cubic-bezier(.2,.8,.2,1) both;
            background: #ffffff;
            border: 4px solid var(--green);
            box-shadow: 0 0 0 5px rgba(5, 150, 105, 0.14);
            height: 26px;
            width: 26px;
        }
        .mx-pip.aware.no {
            border-color: var(--gold);
            box-shadow: 0 0 0 5px rgba(183, 121, 31, 0.14);
        }
        .mx-pip.aware.override {
            background: var(--gold-soft);
            border-color: var(--gold);
            border-style: dashed;
            box-shadow: 0 0 0 5px rgba(183, 121, 31, 0.16);
        }
        .mx-legend-item.flagged .mx-legend-val { color: var(--gold); }
        .mx-legend {
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            margin-top: 18px;
        }
        .mx-legend-item {
            align-items: baseline;
            display: flex;
            gap: 8px;
        }
        .mx-legend-key {
            color: var(--muted);
            font-family: var(--mono);
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            text-transform: uppercase;
        }
        .mx-legend-val {
            color: var(--ink);
            font-family: var(--mono);
            font-size: 1.02rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
        }
        .mx-legend-item.moved .mx-legend-val { color: var(--green); }
        .mx-legend-item.dropped .mx-legend-val { color: var(--gold); }

        /* ── reasoning columns ──────────────────────────────────────── */
        .mx-reason {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 18px;
            box-shadow: 0 12px 30px rgba(15, 23, 42, 0.06);
            height: 100%;
            padding: 16px 18px 18px;
        }
        .mx-reason-head {
            align-items: center;
            border-bottom: 1px solid #eef3f8;
            display: flex;
            gap: 10px;
            justify-content: space-between;
            padding-bottom: 12px;
        }
        .mx-reason-tag {
            border-radius: 999px;
            font-family: var(--mono);
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            padding: 5px 10px;
            text-transform: uppercase;
        }
        .mx-reason.base .mx-reason-tag { background: #f1f5f9; color: #475569; }
        .mx-reason.aware .mx-reason-tag { background: var(--primary-soft); color: #075985; }
        .mx-reason-score {
            color: var(--ink);
            font-family: var(--mono);
            font-size: 1.02rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
        }
        .mx-reason-score small {
            color: var(--muted);
            font-size: 0.68rem;
            font-weight: 500;
            letter-spacing: 0.08em;
            margin-right: 8px;
            text-transform: uppercase;
        }
        .mx-step {
            display: grid;
            gap: 12px;
            grid-template-columns: 22px minmax(0, 1fr);
            padding: 12px 0;
        }
        .mx-step + .mx-step { border-top: 1px dashed #edf2f8; }
        .mx-step-num {
            align-items: center;
            border-radius: 999px;
            display: flex;
            font-family: var(--mono);
            font-size: 0.66rem;
            font-weight: 700;
            height: 22px;
            justify-content: center;
            width: 22px;
        }
        .mx-reason.base .mx-step-num { background: #eef2f7; color: #475569; }
        .mx-reason.aware .mx-step-num { background: var(--primary-soft); color: #075985; }
        .mx-step-title {
            color: var(--ink);
            font-size: 0.92rem;
            font-weight: 900;
            line-height: 1.25;
        }
        .mx-step-copy {
            color: #55677d;
            font-size: 0.84rem;
            font-weight: 650;
            line-height: 1.42;
            margin-top: 4px;
        }

        /* ── gray-zone strip ────────────────────────────────────────── */
        .mx-gray {
            align-items: center;
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 16px;
            display: flex;
            flex-wrap: wrap;
            gap: 14px;
            margin-top: 18px;
            padding: 12px 16px;
        }
        .mx-gray.on { background: var(--violet-soft); border-color: #d6cdf5; }
        .mx-gray-badge {
            background: #f1f5f9;
            border-radius: 999px;
            color: #475569;
            font-family: var(--mono);
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            padding: 5px 10px;
            text-transform: uppercase;
            white-space: nowrap;
        }
        .mx-gray.on .mx-gray-badge { background: var(--violet); color: #ffffff; }
        .mx-gray-copy {
            color: #3f5068;
            flex: 1 1 340px;
            font-size: 0.86rem;
            font-weight: 700;
            line-height: 1.35;
        }
        .mx-gray-meta {
            color: var(--muted);
            font-family: var(--mono);
            font-size: 0.68rem;
            font-weight: 500;
            white-space: nowrap;
        }

        /* ── Origins: cards that launch the matcher ─────────────────── */
        .og-grid {
            display: grid;
            gap: 14px;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
        }
        .og-card {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 18px;
            box-shadow: 0 10px 26px rgba(15, 23, 42, 0.05);
            display: block;
            padding: 16px 18px;
            position: relative;
            text-decoration: none !important;
            transition: border-color 180ms ease, box-shadow 180ms ease, transform 180ms ease;
        }
        .og-card:hover {
            border-color: var(--primary-strong);
            box-shadow: 0 18px 38px rgba(15, 23, 42, 0.12);
            transform: translateY(-3px);
        }
        .og-card:focus-visible {
            outline: 3px solid var(--primary-strong);
            outline-offset: 3px;
        }
        .og-card-title {
            color: var(--ink);
            font-size: 1rem;
            font-weight: 900;
            letter-spacing: -0.01em;
            padding-right: 26px;
        }
        .og-card-pair {
            align-items: center;
            display: flex;
            flex-wrap: wrap;
            gap: 7px;
            margin-top: 10px;
        }
        .og-name {
            background: #f6f9fc;
            border: 1px solid #e3ebf4;
            border-radius: 8px;
            color: #1e293b;
            font-family: var(--mono);
            font-size: 0.74rem;
            font-weight: 500;
            padding: 4px 8px;
        }
        .og-vs {
            color: #94a3b8;
            font-family: var(--mono);
            font-size: 0.66rem;
            font-weight: 700;
        }
        .og-card-copy {
            color: #55677d;
            font-size: 0.83rem;
            font-weight: 650;
            line-height: 1.42;
            margin-top: 11px;
        }
        .og-run {
            color: #cbd5e1;
            font-size: 1.05rem;
            font-weight: 900;
            position: absolute;
            right: 16px;
            top: 15px;
            transition: color 180ms ease, transform 180ms ease;
        }
        .og-card:hover .og-run {
            color: var(--primary-strong);
            transform: translateX(3px);
        }
        .og-roles {
            display: grid;
            gap: 12px;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            margin-bottom: 20px;
        }
        .og-role {
            background: #ffffff;
            border: 1px solid var(--line);
            border-left: 4px solid var(--primary-strong);
            border-radius: 14px;
            padding: 13px 16px;
        }
        .og-role.aware { border-left-color: var(--green); }
        .og-role.gray { border-left-color: var(--violet); }
        .og-role-name {
            color: var(--ink);
            font-size: 0.92rem;
            font-weight: 900;
        }
        .og-role-copy {
            color: #55677d;
            font-size: 0.82rem;
            font-weight: 650;
            line-height: 1.4;
            margin-top: 5px;
        }

        /* ── Evaluation: dataset comparison cards ───────────────────── */
        .ev-kpis {
            display: grid;
            gap: 12px;
            grid-template-columns: repeat(6, minmax(0, 1fr));
            margin: 16px 0 22px;
        }
        .ev-kpi {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 14px;
            box-shadow: 0 10px 26px rgba(15, 23, 42, 0.05);
            min-height: 104px;
            padding: 15px 16px;
        }
        .ev-kpi-label {
            color: #64748b;
            font-family: var(--mono);
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
        }
        .ev-kpi-value {
            color: var(--ink);
            font-family: var(--mono);
            font-size: 1.42rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            line-height: 1;
            margin-top: 14px;
        }
        .ev-kpi-note {
            color: var(--green);
            font-size: 0.76rem;
            font-weight: 900;
            line-height: 1.25;
            margin-top: 12px;
        }
        .ev-grid {
            display: grid;
            gap: 16px;
            grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
        }
        .ev-card {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 20px;
            box-shadow: 0 14px 34px rgba(15, 23, 42, 0.06);
            padding: 18px 20px 20px;
        }
        .ev-card-head {
            align-items: start;
            border-bottom: 1px solid #eef3f8;
            display: grid;
            gap: 12px;
            grid-template-columns: minmax(0, 1fr) auto;
            padding-bottom: 14px;
        }
        .ev-card-title {
            color: var(--ink);
            font-size: 1.04rem;
            font-weight: 900;
            letter-spacing: -0.01em;
            line-height: 1.2;
        }
        .ev-card-rows {
            color: var(--muted);
            font-family: var(--mono);
            font-size: 0.66rem;
            font-weight: 500;
            margin-top: 5px;
        }
        .ev-lift {
            border-radius: 12px;
            padding: 8px 12px;
            text-align: center;
            white-space: nowrap;
        }
        .ev-lift.up { background: var(--green-soft); }
        .ev-lift.flat { background: #f1f5f9; }
        .ev-lift-value {
            font-family: var(--mono);
            font-size: 1.18rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            line-height: 1;
        }
        .ev-lift.up .ev-lift-value { color: var(--green); }
        .ev-lift.flat .ev-lift-value { color: var(--muted); }
        .ev-lift-label {
            color: var(--muted);
            font-family: var(--mono);
            font-size: 0.56rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            margin-top: 5px;
            text-transform: uppercase;
        }
        .ev-metric { margin-top: 14px; }
        .ev-metric-top {
            align-items: baseline;
            display: flex;
            justify-content: space-between;
            margin-bottom: 6px;
        }
        .ev-metric-name {
            color: #334155;
            font-size: 0.8rem;
            font-weight: 850;
        }
        .ev-metric-nums {
            color: var(--muted);
            font-family: var(--mono);
            font-size: 0.72rem;
            font-weight: 500;
            font-variant-numeric: tabular-nums;
        }
        .ev-metric-nums b {
            color: var(--ink);
            font-weight: 700;
        }
        .ev-bar {
            background: #eef3f8;
            border-radius: 999px;
            height: 7px;
            overflow: hidden;
        }
        .ev-bar + .ev-bar { margin-top: 4px; }
        .ev-bar-fill {
            border-radius: 999px;
            height: 100%;
        }
        .ev-bar-fill.base { background: #a9b8cc; }
        .ev-bar-fill.aware { background: linear-gradient(90deg, var(--primary-strong), var(--green)); }
        .ev-counts {
            border-top: 1px solid #eef3f8;
            display: grid;
            gap: 8px;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            margin-top: 16px;
            padding-top: 14px;
        }
        .ev-count-label {
            color: #94a3b8;
            font-family: var(--mono);
            font-size: 0.58rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            text-transform: uppercase;
        }
        .ev-count-value {
            color: var(--ink);
            font-family: var(--mono);
            font-size: 0.86rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            margin-top: 3px;
        }
        .ev-count-move {
            font-family: var(--mono);
            font-size: 0.64rem;
            font-weight: 700;
            margin-top: 2px;
        }
        .ev-count-move.good { color: var(--green); }
        .ev-count-move.bad { color: var(--gold); }
        .ev-count-move.flat { color: #b6c3d6; }

        /* caught cards become launchers too */
        a.caught-card {
            display: block;
            text-decoration: none !important;
            transition: border-color 180ms ease, box-shadow 180ms ease, transform 180ms ease;
        }
        a.caught-card:hover {
            border-color: var(--primary-strong);
            box-shadow: 0 16px 34px rgba(15, 23, 42, 0.12);
            transform: translateY(-3px);
        }
        a.caught-card:focus-visible {
            outline: 3px solid var(--primary-strong);
            outline-offset: 3px;
        }

        @keyframes mx-land {
            0% { opacity: 0; transform: translate(-50%, -50%) scale(.3); }
            70% { opacity: 1; transform: translate(-50%, -50%) scale(1.18); }
            100% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
        }
        @media (prefers-reduced-motion: reduce) {
            .mx-pip.aware { animation: none !important; }
            .og-card:hover,
            a.caught-card:hover { transform: none; }
        }
        @media (max-width: 900px) {
            .culture-example-list {
                grid-template-columns: 1fr;
            }
            .culture-example-scores {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }
        .tiebreaker-card {
            background: linear-gradient(135deg, #ffffff, #f4f8ff);
            border: 1px solid #cfe2ff;
            border-radius: 10px;
            padding: 18px;
            margin-top: 12px;
        }
        .tiebreaker-header {
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 14px;
            margin-bottom: 14px;
        }
        .tiebreaker-title {
            color: var(--ink);
            font-size: 1.05rem;
            font-weight: 850;
            margin-bottom: 5px;
        }
        .tiebreaker-subtitle {
            color: var(--muted);
            font-size: 0.88rem;
            line-height: 1.45;
        }
        .tiebreaker-badge {
            background: var(--violet-soft);
            border: 1px solid #d8d0ff;
            border-radius: 999px;
            color: #4c1d95;
            font-size: 0.78rem;
            font-weight: 850;
            padding: 7px 10px;
            white-space: nowrap;
        }
        .tiebreaker-metrics {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(112px, 1fr));
            gap: 10px;
            margin: 12px 0 14px;
        }
        .tiebreaker-metric {
            background: #ffffff;
            border: 1px solid var(--line);
            border-radius: 8px;
            padding: 10px;
        }
        .tiebreaker-metric-label {
            color: var(--muted);
            font-size: 0.7rem;
            font-weight: 850;
            letter-spacing: 0.06em;
            text-transform: uppercase;
        }
        .tiebreaker-metric-value {
            color: var(--ink);
            font-size: 1.02rem;
            font-weight: 850;
            margin-top: 3px;
            overflow-wrap: break-word;
            white-space: normal;
        }
        .evidence-list {
            margin: 8px 0 0;
            padding-left: 18px;
            color: #475569;
            font-size: 0.88rem;
            line-height: 1.5;
        }
        div[data-testid="stTextInput"] input,
        div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
            border-radius: 8px;
            background-color: #ffffff;
            border-color: #cbd5e1;
            color: #0f172a;
        }
        div[data-testid="stWidgetLabel"] p,
        div[data-testid="stWidgetLabel"] label,
        div[data-testid="stRadio"] label p,
        div[data-testid="stCaptionContainer"] {
            color: #334155 !important;
        }
        .st-key-name_pair_workspace {
            background: var(--panel) !important;
            border: 1px solid var(--line) !important;
            border-top: 3px solid var(--primary) !important;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.08) !important;
            border-radius: 10px !important;
        }
        .st-key-name_pair_workspace div[data-testid="stWidgetLabel"] p,
        .st-key-name_pair_workspace div[data-testid="stWidgetLabel"] label,
        .st-key-name_pair_workspace div[data-testid="stRadio"] label p,
        .st-key-name_pair_workspace div[data-testid="stCaptionContainer"],
        .st-key-name_pair_workspace label,
        .st-key-name_pair_workspace span {
            color: #334155 !important;
            font-weight: 750;
            font-size: 0.92rem;
        }
        .st-key-name_pair_workspace div[data-testid="stTextInput"] input,
        .st-key-name_pair_workspace div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
            background-color: #ffffff !important;
            border: 1px solid #cbd5e1 !important;
            color: #0f172a !important;
            font-weight: 650;
            font-size: 0.98rem;
        }
        .st-key-name_pair_workspace div[data-testid="stTextInput"] input:focus {
            border-color: var(--primary-strong) !important;
            box-shadow: 0 0 0 1px rgba(14, 165, 233, 0.25) !important;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-color: var(--line);
            border-radius: 10px;
            background: rgba(255, 255, 255, 0.78);
        }
        div[data-testid="stTabs"] [data-baseweb="tab-list"] {
            background: rgba(255, 255, 255, 0.80);
            border: 1px solid var(--line);
            border-radius: 10px;
            gap: 4px;
            padding: 6px;
            margin-top: 12px;
        }
        div[data-testid="stTabs"] [data-baseweb="tab"] {
            border-radius: 8px;
            color: #475569;
            font-weight: 800;
            padding: 10px 14px;
        }
        div[data-testid="stTabs"] [aria-selected="true"] {
            background: var(--primary-soft);
            color: #1d4ed8;
        }
        div[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
            background: transparent;
        }
        div[data-testid="stTabs"] [data-baseweb="tab-panel"] {
            padding-top: 12px;
        }
        /* Each lane needs roughly 640px before the seven word nodes start colliding. */
        @media (max-width: 1300px) {
            .gw-lanes,
            .gw-narrate {
                grid-template-columns: 1fr;
            }
            .gw-pair.b {
                text-align: left;
            }
        }
        @media (max-width: 680px) {
            .gw-canvas {
                height: 760px;
            }
            .gw-ledger {
                padding: 8px 9px;
                width: 156px;
            }
            .gw-step { grid-template-columns: 32px minmax(0, 1fr); gap: 6px; }
            .gw-step-why { font-size: 0.64rem; }
            .gw-orb {
                font-size: 0.68rem;
                height: 66px;
                width: 66px;
            }
            .gw-node.tok .gw-orb {
                font-size: 0.6rem;
                height: 44px;
                width: 44px;
            }
            .gw-node.name .gw-orb {
                height: 84px;
                width: 84px;
            }
            .gw-node.hub .gw-orb {
                font-size: 0.64rem;
                height: 82px;
                width: 82px;
            }
            .gw-node.score .gw-orb {
                height: 70px;
                width: 70px;
            }
            .gw-orb-cap { font-size: 0.66rem; }
            .gw-node.name .gw-orb-cap { font-size: 0.58rem; }
            .gw-node.hub .gw-orb-cap { font-size: 0.68rem; }
            .gw-orb-num { font-size: 1.15rem; }
            .gw-readout {
                left: calc(100% + 8px);
                padding: 8px 9px;
                width: 132px;
            }
        }
        @media (max-width: 760px) {
            .top-nav {
                grid-template-columns: 1fr;
                gap: 10px;
            }
            .nav-brand {
                justify-content: flex-start;
                min-width: 0;
            }
            .nav-actions {
                justify-content: flex-start;
            }
            .nav-links {
                justify-content: flex-start;
                flex-wrap: wrap;
                overflow-x: visible;
                padding-bottom: 2px;
            }
            .hero-title {
                font-size: 1.8rem;
            }
            .hero-topline {
                display: flex;
                flex-wrap: wrap;
                padding: 28px 16px 0;
            }
            .hero-grid {
                display: block;
                padding: 0 16px 24px;
            }
            .hero-actions {
                flex-wrap: wrap;
                justify-content: flex-start;
            }
            .guardrail-card {
                margin-top: 16px;
            }
            .metric-strip {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
            .demo-flow,
            .impact-kpis,
            .impact-grid,
            .score-story {
                grid-template-columns: 1fr;
            }
            .convention-band,
            .convention-grid,
            .case-board,
            .case-insight,
            .case-graph,
            .graph-converge,
            .case-name-strip,
            .case-summary-grid {
                grid-template-columns: 1fr;
            }
            .origin-tree-header,
            .origin-tree-level.two,
            .origin-tree-level.three {
                grid-template-columns: 1fr;
            }
            .gw-shell {
                padding: 14px;
            }
            .gw-lanes,
            .model-split,
            .tree-row,
            .tree-row.two,
            .model-map-header {
                grid-template-columns: 1fr;
            }
            .gw-pair.b {
                text-align: left;
            }
            .gw-canvas {
                height: 790px;
            }
            .gw-readout {
                width: 180px;
            }
            .gw-fact {
                font-size: 0.62rem;
                margin-top: 5px;
                padding: 4px 7px;
            }
            .gw-fact-why { font-size: 0.54rem; }
            .gw-ledger {
                padding: 9px 10px 8px;
                width: 172px;
            }
            .gw-step {
                gap: 6px;
                grid-template-columns: 32px minmax(0, 1fr);
                padding-top: 8px;
            }
            .gw-step-why { font-size: 0.64rem; }
            .gw-step-out { font-size: 0.53rem; }
            .model-outcome {
                text-align: left;
            }
            .origin-tree-badge {
                justify-self: start;
            }
            .case-link-pill {
                justify-self: start;
            }
            .tiebreaker-header {
                display: block;
            }
            .tiebreaker-badge {
                display: inline-flex;
                margin-top: 10px;
            }
            .tiebreaker-metrics {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_score(score: float) -> str:
    return f"{score:.2f}"


def decision_label(decision: bool) -> str:
    return "Match" if decision else "No match"


def decision_class(decision: bool) -> str:
    return "good" if decision else "bad"


def rule_label(rule: str) -> str:
    labels = {
        "baseline": "Baseline string similarity",
        "initial_expansion": "Initial expansion",
        "token_role_guard": "Given-name / surname guard",
        "transliteration_alias": "Cross-script transliteration",
        "nickname_normalization": "Nickname normalization",
        "family_name_order": "Family-name order",
        "particle_folding": "Surname particle folding",
        "patronymic_marker_folding": "Patronymic marker folding",
        "optional_patronymic_middle": "Optional patronymic middle name",
        "compound_surname_overlap": "Compound surname overlap",
    }
    return labels.get(rule, rule.replace("_", " ").title())


def explain_rule_step(smart) -> str:
    if smart.rule == "baseline":
        return "No name-pattern rule changed the score, so the smarter matcher kept the basic comparison."
    return f"It used the {rule_label(smart.rule).lower()} pattern. {smart.explanation}"


def tokens_from_result_name(name: str) -> list[str]:
    return [
        token.strip(".,'\"()[]{}").lower()
        for token in name.replace("-", " ").split()
        if token.strip(".,'\"()[]{}")
    ]


def display_tokens(name: str) -> list[str]:
    return [token.strip(".,'\"()[]{}") for token in name.replace("-", " ").split() if token.strip(".,'\"()[]{}")]


def pair_tokens(smart) -> tuple[list[str], list[str]]:
    return tokens_from_result_name(smart.name_a), tokens_from_result_name(smart.name_b)


def shared_token_text(tokens_a: list[str], tokens_b: list[str]) -> str:
    shared = sorted(set(tokens_a) & set(tokens_b))
    if not shared:
        return "The two names do not share an obvious word."
    return f"The two names share {', '.join(shared)}."


def first_last(tokens: list[str]) -> tuple[str, str] | None:
    if len(tokens) < 2:
        return None
    return tokens[0], tokens[-1]


def baseline_specific_text(baseline) -> str:
    tokens_a = tokens_from_result_name(baseline.name_a)
    tokens_b = tokens_from_result_name(baseline.name_b)
    shared_text = shared_token_text(tokens_a, tokens_b)
    names_a = first_last(tokens_a)
    names_b = first_last(tokens_b)
    if names_a and names_b and names_a[1] == names_b[1] and names_a[0] != names_b[0]:
        return f"{shared_text} Because the shared word is the last name, the baseline can over-score the pair."
    if tokens_a == list(reversed(tokens_b)):
        return f"The same words appear in reverse order: {' '.join(display_tokens(baseline.name_a))} versus {' '.join(display_tokens(baseline.name_b))}."
    return f"{shared_text} The baseline treats that overlap as general similarity."


def detected_particle_text(smart) -> str | None:
    tokens = tokens_from_result_name(smart.name_a) + tokens_from_result_name(smart.name_b)
    particles = sorted({token for token in tokens if token in SURNAME_PARTICLES})
    if particles:
        return f"surname particle(s): {', '.join(particles)}"
    return None


def detected_patronymic_text(smart) -> str | None:
    tokens = tokens_from_result_name(smart.name_a) + tokens_from_result_name(smart.name_b)
    markers = sorted({token for token in tokens if token in PATRONYMIC_MARKERS})
    if markers:
        return f"patronymic marker(s): {', '.join(markers)}"
    return None


def pattern_text_for_rule(smart) -> str:
    rule_patterns = {
        "initial_expansion": "initials that may stand for full names",
        "token_role_guard": "shared surnames with different given names",
        "transliteration_alias": "the same name written across different scripts",
        "nickname_normalization": "common nickname variants",
        "family_name_order": "family-name-first versus given-name-first order",
        "particle_folding": "surname particles such as van, der, de, del, al, or von",
        "patronymic_marker_folding": "patronymic markers such as bin, ibn, bint, or bt",
        "optional_patronymic_middle": "optional patronymic middle names",
        "compound_surname_overlap": "multi-part or compound surnames",
        "baseline": "ordinary spelling and word similarity",
    }
    details = [rule_patterns.get(smart.rule, rule_label(smart.rule).lower())]
    particle_text = detected_particle_text(smart)
    patronymic_text = detected_patronymic_text(smart)
    if particle_text:
        details.append(particle_text)
    if patronymic_text:
        details.append(patronymic_text)
    return "; ".join(details)


def specific_pattern_text(smart) -> str:
    tokens_a, tokens_b = pair_tokens(smart)

    if smart.rule == "token_role_guard":
        names_a = first_last(tokens_a)
        names_b = first_last(tokens_b)
        if names_a and names_b:
            first_a, last_a = names_a
            first_b, last_b = names_b
            if last_a == last_b and first_a != first_b:
                surname_prior = describe_prior(last_a, "surname")
                if surname_prior:
                    return (
                        f"Both records share the surname {last_a}, but {surname_prior}. "
                        f"The given names are {first_a} and {first_b}, so the shared surname is weak evidence by itself."
                    )
            if first_a == first_b and last_a != last_b:
                given_prior = describe_prior(first_a, "given")
                if given_prior:
                    return (
                        f"Both records share the given name {first_a}, and {given_prior}. "
                        f"The surnames are {last_a} and {last_b}, so the shared given name is weak evidence by itself."
                    )
            return (
                f"The records share one name part, but the other role-bearing token differs: "
                f"{first_a} {last_a} versus {first_b} {last_b}. That makes this look like two different records."
            )

    if smart.rule == "initial_expansion":
        for short_token in tokens_a + tokens_b:
            if len(short_token) == 1:
                expanded = [token for token in tokens_a + tokens_b if len(token) > 1 and token.startswith(short_token)]
                if expanded:
                    return f"The initial {short_token.upper()}. lines up with the fuller name {expanded[0].title()}."
        return "An initial in one record lines up with a fuller name in the other record."

    if smart.rule == "transliteration_alias":
        return (
            f"{smart.name_a} and {smart.name_b} are written in different scripts, so the matcher checks "
            "known transliteration/romanization variants before deciding."
        )

    if smart.rule == "particle_folding":
        particle_text = detected_particle_text(smart)
        if particle_text:
            return f"The matcher noticed {particle_text}. It treats those particles as part of surname structure instead of ordinary extra words."
        return "The matcher noticed surname particles and compares the names after accounting for them."

    if smart.rule == "family_name_order":
        return (
            f"The same name parts appear in a different order: {smart.name_a} versus {smart.name_b}. "
            "The matcher checks whether this is family-name-first ordering."
        )

    if smart.rule == "nickname_normalization":
        for token in tokens_a + tokens_b:
            canonical = NICKNAME_PAIRS.get(token)
            if canonical and canonical in tokens_a + tokens_b:
                return f"The matcher recognizes {token.title()} as a common nickname for {canonical.title()}."
        return "The matcher recognizes a common nickname/full-name pair."

    if smart.rule == "patronymic_marker_folding":
        patronymic_text = detected_patronymic_text(smart)
        if patronymic_text:
            return f"The matcher noticed {patronymic_text}. It handles those as relationship markers inside the name."
        return "The matcher noticed patronymic markers and handles them as name-structure words."

    if smart.rule == "optional_patronymic_middle":
        return (
            "The matcher sees the same given name and surname, then treats the middle patronymic as a role-bearing token "
            "that can appear in one source and be omitted in another."
        )

    if smart.rule == "compound_surname_overlap":
        return (
            "The matcher sees a multi-part surname pattern and checks whether one record is a shorter version of the same surname chain."
        )

    return f"The selected pattern is {pattern_text_for_rule(smart)}."


def render_method_steps(steps: list[tuple[str, str]]) -> None:
    html = ['<div class="method-steps">']
    for index, (title, body) in enumerate(steps, start=1):
        html.append(
            '<div class="method-step">'
            f'<div class="method-dot">{index}</div>'
            "<div>"
            f'<div class="method-step-title">{escape(title)}</div>'
            f'<div class="method-step-body">{escape(body)}</div>'
            "</div>"
            "</div>"
        )
    html.append("</div>")
    st.markdown("".join(html), unsafe_allow_html=True)


def score_delta_text(delta: float) -> str:
    if abs(delta) < 0.005:
        return "unchanged"
    direction = "raised" if delta > 0 else "lowered"
    return f"{direction} by {abs(delta):.2f}"


def baseline_component_text(baseline) -> str:
    components = [
        ("direct spelling", baseline.ratio_score),
        ("word-order", baseline.token_sort_score),
        ("shared-token", baseline.token_set_score),
        ("Jaro-Winkler", baseline.jaro_winkler_score),
        ("phonetic", baseline.metaphone_score),
    ]
    best_label, best_score = max(components, key=lambda item: item[1])
    return (
        f"Best baseline signal: {best_label} at {format_score(best_score)}. "
        f"Components: spelling {format_score(baseline.ratio_score)}, token-sort {format_score(baseline.token_sort_score)}, "
        f"token-set {format_score(baseline.token_set_score)}, Jaro-Winkler {format_score(baseline.jaro_winkler_score)}, "
        f"phonetic {format_score(baseline.metaphone_score)}."
    )


def render_score_story(baseline, smart) -> None:
    delta = smart.score - baseline.score
    decision_change = (
        f"{decision_label(baseline.decision)} -> {decision_label(smart.decision)}"
        if baseline.decision != smart.decision
        else f"stays {decision_label(smart.decision)}"
    )
    adjustment_label = "Decision guard" if smart.rule == "token_role_guard" else "Origin adjustment"
    adjustment_value = "score kept" if smart.rule == "token_role_guard" else score_delta_text(delta)
    st.markdown(
        f"""
        <div class="score-story">
            <div class="score-story-card">
                <div class="score-story-label">1. Baseline score</div>
                <div class="score-story-value">{format_score(baseline.score)}</div>
                <div class="score-story-note">General text/phonetic score. Match threshold is {format_score(baseline.threshold)}.</div>
            </div>
            <div class="score-story-card">
                <div class="score-story-label">2. {escape(adjustment_label)}</div>
                <div class="score-story-value">{escape(adjustment_value)}</div>
                <div class="score-story-note">Rule used: {escape(rule_label(smart.rule))}. {escape(smart.explanation)}</div>
            </div>
            <div class="score-story-card">
                <div class="score-story-label">3. Final call</div>
                <div class="score-story-value">{format_score(smart.score)}</div>
                <div class="score-story-note">Decision: {escape(decision_change)} after checking the name structure.</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_model_narrative(baseline, smart) -> None:
    if smart.rule == "token_role_guard":
        smart_summary = (
            "The origin-aware matcher does not reward shared words blindly. It asks what role the shared token plays, "
            "checks public frequency priors when available, keeps the baseline score, and changes only the final decision when a common surname or common given name is weak evidence by itself."
        )
    elif smart.score > baseline.score:
        smart_summary = (
            "The origin-aware matcher starts from the same baseline score, then looks for a name pattern the baseline cannot understand well. "
            "When that pattern explains the difference, it raises the score and recovers a match the baseline was likely to miss."
        )
    else:
        smart_summary = (
            "The origin-aware matcher checks the same name-pattern rules, but keeps the baseline score when no rule should change the decision."
        )
    st.markdown(
        f"""
        <div class="model-narrative">
            <strong>Baseline process:</strong> normalize the two strings, compare spelling, word overlap, word order, and sound-like similarity, then use the single strongest score.
            {escape(baseline_component_text(baseline))}
            <br><br>
            <strong>Origin-aware process:</strong> start with that same baseline score, detect the name pattern, apply the matching rule for that pattern, and explain why the score moved.
            {escape(smart_summary)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def baseline_steps(baseline) -> list[tuple[str, str]]:
    return [
        (
            "Looks at the names as text",
            baseline_specific_text(baseline),
        ),
        (
            "Combines basic similarity metrics",
            baseline_component_text(baseline),
        ),
        (
            "Makes a general decision",
            f"It gives this pair a {format_score(baseline.score)} score and calls it {decision_label(baseline.decision).lower()}.",
        ),
    ]


def convention_aware_steps(smart) -> list[tuple[str, str]]:
    adjustment_title = "Applies a decision guard" if smart.rule == "token_role_guard" else "Adjusts the score for that pattern"
    return [
        (
            "Starts with the same basic comparison",
            f"It first gets the baseline score, which is {format_score(smart.baseline_score)} for this pair, then checks whether name structure should change that score.",
        ),
        (
            "Looks for actual name patterns",
            specific_pattern_text(smart),
        ),
        (
            adjustment_title,
            f"{smart.explanation} Score movement: {score_delta_text(smart.score - smart.baseline_score)}.",
        ),
        (
            "Gives the final decision",
            f"After considering the name pattern, it scores this pair {format_score(smart.score)} and calls it {decision_label(smart.decision).lower()}.",
        ),
    ]


@st.cache_data
def load_evaluations(cache_version: str = EVALUATION_CACHE_VERSION) -> dict[str, list[dict[str, object]]]:
    _ = cache_version
    evaluations = {}
    for label, path in DATASETS.items():
        rows = read_name_pairs(path)
        evaluations[label] = evaluate_smart_rows(rows)
    return evaluations


def baseline_view(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    return [
        {
            **row,
            "predicted": row["baseline_predicted"],
            "score": row["baseline_score"],
        }
        for row in rows
    ]


@st.cache_data
def load_metrics() -> tuple[list[dict[str, object]], list[dict[str, object]], list[dict[str, object]], list[dict[str, object]]]:
    evaluations = load_evaluations()
    baseline_rows = []
    smart_rows = []
    impact_rows = []
    family_rows = []
    for label, evaluated in evaluations.items():
        baseline_eval = baseline_view(evaluated)
        baseline_metrics = compute_metrics(baseline_eval)
        smart_metrics = compute_metrics(evaluated)
        baseline_rows.append(metric_row_from_metrics(label, baseline_metrics))
        smart_rows.append(metric_row_from_metrics(label, smart_metrics))
        impact_rows.append(
            {
                "Dataset": label,
                "Rows": len(evaluated),
                "Baseline": baseline_metrics,
                "Origin-aware": smart_metrics,
                "F1 Lift": smart_metrics.f1 - baseline_metrics.f1,
                "Accuracy Lift": smart_metrics.accuracy - baseline_metrics.accuracy,
                "Errors Reduced": (baseline_metrics.fp + baseline_metrics.fn) - (smart_metrics.fp + smart_metrics.fn),
                "Recovered Positives": sum(
                    1
                    for row in evaluated
                    if row["expected"] is True and row["baseline_predicted"] is False and row["predicted"] is True
                ),
                "Corrected False Matches": sum(
                    1
                    for row in evaluated
                    if row["expected"] is False and row["baseline_predicted"] is True and row["predicted"] is False
                ),
                "Added False Negatives": sum(
                    1
                    for row in evaluated
                    if row["expected"] is True and row["baseline_predicted"] is True and row["predicted"] is False
                ),
                "Added False Positives": sum(
                    1
                    for row in evaluated
                    if row["expected"] is False and row["baseline_predicted"] is False and row["predicted"] is True
                ),
            }
        )

        grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
        for row in evaluated:
            grouped[str(row["convention_family"])].append(row)
        for family, rows in grouped.items():
            family_baseline = compute_metrics(baseline_view(rows))
            family_smart = compute_metrics(rows)
            family_rows.append(
                {
                    "Dataset": label,
                    "Family": family,
                    "Baseline F1": family_baseline.f1,
                    "Origin-aware F1": family_smart.f1,
                    "Lift": family_smart.f1 - family_baseline.f1,
                    "Rows": len(rows),
                }
            )
    return baseline_rows, smart_rows, impact_rows, family_rows


def percent_text(value: float) -> str:
    return f"{value * 100:.0f}%"


def point_text(value: float) -> str:
    sign = "+" if value >= 0 else ""
    return f"{sign}{value * 100:.0f} pts"


def signed_int_text(value: int) -> str:
    sign = "+" if value >= 0 else ""
    return f"{sign}{value}"


def metric_bar_html(label: str, baseline_value: float, smart_value: float) -> str:
    baseline_width = max(0, min(100, baseline_value * 100))
    smart_width = max(0, min(100, smart_value * 100))
    return (
        '<div class="metric-bar-row">'
        f'<div class="metric-bar-label"><span>{escape(label)}</span><span>{percent_text(baseline_value)} -> {percent_text(smart_value)}</span></div>'
        '<div class="bar-pair">'
        '<div class="bar-track">'
        f'<div class="bar-fill baseline" style="width: {baseline_width:.1f}%;"></div>'
        "</div>"
        '<div class="bar-track">'
        f'<div class="bar-fill smart" style="width: {smart_width:.1f}%;"></div>'
        "</div>"
        "</div>"
        "</div>"
    )


def lift_bar_html(row: dict[str, object], max_lift: float) -> str:
    lift = float(row["Lift"])
    width = 0.0 if max_lift <= 0 else max(3.0, min(100.0, lift / max_lift * 100))
    return (
        '<div class="lift-row">'
        f'<div class="lift-name">{escape(family_display_name(str(row["Family"])))}</div>'
        '<div class="bar-track">'
        f'<div class="bar-fill smart" style="width: {width:.1f}%;"></div>'
        "</div>"
        f'<div class="lift-value">{point_text(lift)}</div>'
        "</div>"
    )


def render_impact_visuals(impact_rows: list[dict[str, object]], family_rows: list[dict[str, object]]) -> None:
    if not impact_rows:
        return
    primary = next((row for row in impact_rows if row["Dataset"] == "Week 6 scaled synthetic benchmark"), impact_rows[0])
    baseline = primary["Baseline"]
    smart = primary["Origin-aware"]
    rows = int(primary["Rows"])
    errors_reduced = int(primary["Errors Reduced"])
    recovered_positives = int(primary["Recovered Positives"])
    corrected_false_matches = int(primary["Corrected False Matches"])
    primary_label = display_dataset_label(str(primary["Dataset"]))
    corrected_examples = []
    seen_examples = set()
    for row in load_evaluations()[str(primary["Dataset"])]:
        if not (row["expected"] is False and row["baseline_predicted"] is True and row["predicted"] is False):
            continue
        example_key = (normalize_name(str(row["primary_name"])), normalize_name(str(row["variant_name"])))
        if example_key in seen_examples:
            continue
        seen_examples.add(example_key)
        corrected_examples.append(row)
        if len(corrected_examples) == 4:
            break
    corrected_cards = "".join(
        f'<a class="caught-card" target="_self" href="{matcher_link(str(row["primary_name"]), str(row["variant_name"]))}">'
        f'<div class="caught-title">{escape(str(row["primary_name"]))} vs {escape(str(row["variant_name"]))}</div>'
        f'<div class="caught-note">Baseline called match at {format_score(float(row["baseline_score"]))}; origin-aware caught it as no match using {escape(rule_label(str(row["rule"])))}.</div>'
        "</a>"
        for row in corrected_examples
    )

    metric_bars = "".join(
        [
            metric_bar_html("Precision", baseline.precision, smart.precision),
            metric_bar_html("Recall", baseline.recall, smart.recall),
            metric_bar_html("F1 score", baseline.f1, smart.f1),
            metric_bar_html("Accuracy", baseline.accuracy, smart.accuracy),
        ]
    )

    primary_family_rows = [
        row
        for row in family_rows
        if row["Dataset"] == primary["Dataset"] and float(row["Lift"]) > 0
    ]
    primary_family_rows = sorted(primary_family_rows, key=lambda row: float(row["Lift"]), reverse=True)[:8]
    max_lift = max((float(row["Lift"]) for row in primary_family_rows), default=0.0)
    family_bars = "".join(lift_bar_html(row, max_lift) for row in primary_family_rows)

    st.markdown(
        f"""
        <div class="section-label">Dataset Impact</div>
        <div class="section-subtitle">
            Visual lift from the origin-blind baseline to the origin-aware matcher on the full {escape(primary_label)}.
        </div>
        <div class="impact-shell">
            <div class="impact-kpis">
                <div class="impact-kpi">
                    <div class="impact-kpi-label">Name pairs evaluated</div>
                    <div class="impact-kpi-value">{rows:,}</div>
                    <div class="impact-kpi-note">full benchmark</div>
                </div>
                <div class="impact-kpi">
                    <div class="impact-kpi-label">F1 lift</div>
                    <div class="impact-kpi-value">{point_text(float(primary["F1 Lift"]))}</div>
                    <div class="impact-kpi-note">{percent_text(baseline.f1)} -> {percent_text(smart.f1)}</div>
                </div>
                <div class="impact-kpi">
                    <div class="impact-kpi-label">Accuracy lift</div>
                    <div class="impact-kpi-value">{point_text(float(primary["Accuracy Lift"]))}</div>
                    <div class="impact-kpi-note">{percent_text(baseline.accuracy)} -> {percent_text(smart.accuracy)}</div>
                </div>
                <div class="impact-kpi">
                    <div class="impact-kpi-label">Baseline misses recovered</div>
                    <div class="impact-kpi-value">{recovered_positives:,}</div>
                    <div class="impact-kpi-note">true matches baseline missed</div>
                </div>
                <div class="impact-kpi">
                    <div class="impact-kpi-label">False matches caught</div>
                    <div class="impact-kpi-value">{corrected_false_matches:,}</div>
                    <div class="impact-kpi-note">baseline match calls corrected</div>
                </div>
                <div class="impact-kpi">
                    <div class="impact-kpi-label">Errors reduced</div>
                    <div class="impact-kpi-value">{signed_int_text(errors_reduced)}</div>
                    <div class="impact-kpi-note">fewer wrong calls</div>
                </div>
            </div>
            <div class="visual-title">Specific Baseline False Matches Caught</div>
            <div class="visual-subtitle">These are negative pairs where the baseline said match, but the origin-aware matcher corrected the call.</div>
            <div class="caught-grid">{corrected_cards}</div>
            <div class="impact-grid">
                <div class="visual-panel">
                    <div class="visual-title">Overall Metric Movement</div>
                    <div class="visual-subtitle">Each metric compares baseline first, then origin-aware below it.</div>
                    {metric_bars}
                    <div class="chart-legend">
                        <span class="legend-item"><span class="legend-swatch" style="background:#94a3b8;"></span>Baseline</span>
                        <span class="legend-item"><span class="legend-swatch" style="background:#34d399;"></span>Origin-aware</span>
                    </div>
                </div>
                <div class="visual-panel">
                    <div class="visual-title">Largest F1 Gains By Name Pattern</div>
                    <div class="visual-subtitle">Where the origin-aware rules helped most on the full benchmark.</div>
                    {family_bars}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_decision_card(title: str, decision: bool, score: float, body: str, badge: str, variant: str | None = None) -> None:
    card_class = variant or decision_class(decision)
    st.markdown(
        f"""
        <div class="decision-card {card_class}">
            <div class="card-kicker">{escape(title)}</div>
            <div class="decision-line">
                <div class="decision-word">{escape(decision_label(decision))}</div>
                <div class="score">{escape(format_score(score))}</div>
            </div>
            <span class="tag">{escape(badge)}</span>
            <div class="explain">{escape(body)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_detection(name: str, label: str) -> None:
    detection = detect_convention(name)
    families = ", ".join(rule_label(family) for family in detection.detected_families)
    transliteration = "Yes" if detection.needs_transliteration else "No"
    st.markdown(
        f"""
        <div class="mini-card">
            <div class="mini-title">{escape(label)}</div>
            <div class="name-chip">{escape(name)}</div>
            <div style="height: 12px;"></div>
            <div class="mini-value">Script: {escape(detection.dominant_script)}</div>
            <div class="mini-value">Structure: {escape(families)}</div>
            <div class="mini-value">Needs transliteration: {escape(transliteration)}</div>
            <div class="muted">{escape(detection.explanation)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def component_bar(label: str, value: float) -> str:
    width = max(0, min(100, int(round(value * 100))))
    return (
        '<div class="case-component">'
        f'<div class="case-component-name">{escape(label)}</div>'
        '<div class="case-component-track">'
        f'<div class="case-component-fill" style="width: {width}%;"></div>'
        "</div>"
        f'<div class="case-component-value">{format_score(value)}</div>'
        "</div>"
    )


def flow_node(index: int, title: str, body: str, extra_html: str = "") -> str:
    return (
        '<div class="case-flow-node">'
        f'<div class="case-node-dot">{index}</div>'
        '<div class="case-node-card">'
        f'<div class="case-node-title">{escape(title)}</div>'
        f'<div class="case-node-copy">{escape(body)}</div>'
        f"{extra_html}"
        "</div>"
        "</div>"
    )


def token_row(tokens: list[tuple[str, str]]) -> str:
    chips = "".join(
        f'<span class="case-token {escape(kind)}">{escape(label)}</span>'
        for label, kind in tokens
    )
    return f'<div class="case-token-row">{chips}</div>'


def graph_node(title: str, body: str, variant: str = "", extra_html: str = "") -> str:
    return (
        f'<div class="graph-node {escape(variant)}">'
        f'<div class="graph-node-title">{escape(title)}</div>'
        f'<div class="graph-node-copy">{escape(body)}</div>'
        f"{extra_html}"
        "</div>"
    )


def graph_edge(label: str) -> str:
    return (
        '<div class="graph-edge">'
        "<span></span>"
        f'<div class="graph-edge-label">{escape(label)}</div>'
        "<span></span>"
        "</div>"
    )


def step_progress_html(steps: list[dict[str, str]], active_index: int, variant: str) -> str:
    parts = []
    for index, step in enumerate(steps):
        if index < active_index:
            state_class = "done"
            marker = "&#10003;"
            status_label = "Completed"
            status_class = "completed"
        elif index == active_index:
            state_class = f"active {escape(variant)}"
            marker = str(index + 1)
            status_label = "In progress"
            status_class = "in-progress"
        else:
            state_class = "pending"
            marker = "&bull;"
            status_label = "Pending"
            status_class = "pending"
        expanded_content = (
            f'<div class="step-node-copy">{escape(step["body"])}</div>'
            '<div class="step-evidence">'
            f'<div class="step-evidence-copy">{step["evidence"]}</div>'
            "</div>"
            f'<div class="step-next-hint">{escape(step["hint"])}</div>'
        )
        parts.append(
            f'<div class="step-node {state_class}">'
            f'<div class="step-node-number">{marker}</div>'
            "<div>"
            f'<div class="step-node-meta">Step {index + 1}</div>'
            f'<div class="step-node-label">{escape(step["title"])}</div>'
            f'<div class="step-status {status_class}">{status_label}</div>'
            f"{expanded_content}"
            "</div>"
            "</div>"
        )
    return f'<div class="step-node-tree">{"".join(parts)}</div>'


def step_panel_html(steps: list[dict[str, str]], active_index: int, variant: str) -> str:
    return step_progress_html(steps, active_index, variant)


def advance_case_step(key: str, total: int) -> None:
    st.session_state[key] = (int(st.session_state.get(key, 0)) + 1) % total


_VOWELS = set("aeiou")


def _consonants(token: str) -> str:
    """The consonant skeleton, which survives most transliteration choices."""
    return "".join(letter for letter in token if letter not in _VOWELS)


def flatten_html(markup: str) -> str:
    """Collapse multi-line markup to one line so Streamlit does not read it as a code block.

    Lines are joined with a space so prose that wraps in the source keeps its word breaks,
    then whitespace between tags is squeezed back out so inline elements do not gain gaps.
    """
    joined = " ".join(line.strip() for line in markup.splitlines() if line.strip())
    return re.sub(r">\s+<", "><", joined)


def render_case_study_tab() -> None:
    """Render the How It Works walkthrough: both matchers stepping through the same graph side by side."""
    cases = {
        "Middle Eastern structure": {
            "name_a": "Omar ibn al Khattab",
            "name_b": "Umar b. Khattab",
            "tokens_a": [("Omar", "given"), ("ibn", "marker"), ("al", "particle"), ("Khattab", "family")],
            "tokens_b": [("Umar", "given"), ("b.", "marker"), ("Khattab", "family")],
            "fold_title": "rules this pattern fires",
            "fold_facts": [("marker", "ibn = b. (same marker)"), ("particle", "al -> particle, dropped")],
            "bonds": [(1, 1, "marker"), (0, 0, "given"), (3, 2, "family")],
            "steps": [
                ("Read the pair", [("both", "Both matchers receive the same two spellings. Nothing has been interpreted yet.")]),
                (
                    "Break the name apart",
                    [
                        ("base", "Seven words, every one the same kind of thing."),
                        ("aware", "The same seven words, each labelled with the part it plays."),
                    ],
                ),
                (
                    "Look for evidence",
                    [
                        ("base", "Measures spelling, sound, word overlap and word order."),
                        ("aware", "Folds <b>ibn</b> and <b>b.</b> into one marker, and drops the particle <b>al</b>."),
                    ],
                ),
                (
                    "Weigh what matters",
                    [
                        ("base", "There is no structure step, so the raw string score stands."),
                        ("aware", "Compares given to given, marker to marker, family to family."),
                    ],
                ),
                (
                    "Decide",
                    [
                        ("base", "The baseline stays under the cutoff. No match."),
                        ("aware", "The structure-adjusted score clears the cutoff. Match."),
                    ],
                ),
            ],
        },
        "South Indian initials": {
            "name_a": "C. V. Raman",
            "name_b": "Chandrasekhara Venkata Raman",
            "tokens_a": [("C.", "initial"), ("V.", "initial"), ("Raman", "family")],
            "tokens_b": [("Chandrasekhara", "given"), ("Venkata", "given"), ("Raman", "family")],
            "fold_title": "rules this pattern fires",
            "fold_facts": [("initial", "C. -> Chandrasekhara"), ("initial", "V. -> Venkata")],
            "bonds": [(0, 0, "initial"), (1, 1, "initial"), (2, 2, "family")],
            "steps": [
                ("Read the pair", [("both", "Both matchers receive one abbreviated record and one full record.")]),
                (
                    "Break the name apart",
                    [
                        ("base", "The initials are just short text tokens."),
                        ("aware", "The initials are labelled as possible expanded name parts."),
                    ],
                ),
                (
                    "Look for evidence",
                    [
                        ("base", "Measures spelling, sound, word overlap and word order."),
                        ("aware", "Checks whether <b>C.</b> and <b>V.</b> can stand for the two fuller name parts."),
                    ],
                ),
                (
                    "Weigh what matters",
                    [
                        ("base", "The missing letters keep the generic score low."),
                        ("aware", "Aligns initial to full name, initial to full name, and surname to surname."),
                    ],
                ),
                (
                    "Decide",
                    [
                        ("base", "The baseline stays under the cutoff. No match."),
                        ("aware", "The initial-expansion rule clears the cutoff. Match."),
                    ],
                ),
            ],
        },
    }
    case_key = "case_study_example"
    st.session_state.setdefault(case_key, "Middle Eastern structure")
    selected_case = st.session_state[case_key]
    case = cases[selected_case]

    switch_cols = st.columns([1.4, 1.4, 6], gap="small")
    for label, column in zip(cases, switch_cols[:2]):
        with column:
            if st.button(label, key=f"case_example_{label}", width="stretch", type="primary" if selected_case == label else "secondary"):
                st.session_state[case_key] = label
                st.session_state["case_manual_step"] = 0
                st.rerun()

    name_a = str(case["name_a"])
    name_b = str(case["name_b"])
    baseline = score_pair(name_a, name_b)
    smart = score_pair_convention_aware(name_a, name_b)
    base_score = format_score(baseline.score)
    smart_score = format_score(smart.score)
    threshold = format_score(baseline.threshold)
    lift = smart.score - baseline.score

    # Every number and rule name below comes from the matcher itself, so the walkthrough
    # cannot drift away from what the app actually scores.
    # One plain-English line per rule, naming the word it actually acted on.
    reason_leads = {
        "particle_folding": ("drops the particle", "drop"),
        "patronymic_marker_alias": ("", "swap"),
        "patronymic_marker_folding": ("drops the marker", "drop"),
        "optional_patronymic_middle": ("drops the middle patronymic", "drop"),
        "initial_expansion": ("expands the initial", "link"),
        "nickname_normalization": ("", "swap"),
        "romanization_variant": ("", "swap"),
        "family_name_order": ("reads the second name in the other order", None),
        "compound_surname_overlap": ("allows one record to carry more of the surname", None),
        "transliteration_alias": ("matches the two spellings across scripts", None),
    }

    def spell(token: str) -> str:
        """Normalization lowercases and strips the period; put an initial back the way it reads."""
        return f"{token.upper()}." if len(token) == 1 else token

    def stage_reason(stage) -> str:
        lead, mark = reason_leads.get(stage.key, (stage.label, None))
        if mark is None:
            return lead
        # Both names can contribute the same word once they are canonicalized, so dedupe.
        hits = list(
            dict.fromkeys(text for text, kind in stage.tokens_a + stage.tokens_b if kind == mark)
        )
        if not hits:
            return stage.label
        if mark == "swap":
            old, _, new = hits[0].partition(" -> ")
            return f'reads "{spell(old)}" as "{spell(new)}"'
        quoted = ", ".join(f'"{spell(hit)}"' for hit in hits[:3])
        return f"{lead}{'s' if len(hits) > 1 else ''} {quoted}"

    stages = [stage for stage in explain_score_stages(name_a, name_b) if stage.status != "skipped"]
    applied_stages = [stage for stage in stages if stage.status != "start"]
    winning_stage = next(
        (stage for stage in reversed(applied_stages) if stage.status in {"adopted", "confirmed"}),
        None,
    )

    # Name only the rules that moved the score; the rest are a short tail so the caption
    # stays one readable sentence however many rules the pattern happens to fire.
    def stage_phrase(stage) -> str:
        return f"{stage_reason(stage)} (<b>{format_score(stage.candidate)}</b>)"

    movers = [stage for stage in applied_stages if stage.status in {"adopted", "confirmed"}]
    passed_over = len(applied_stages) - len(movers)
    if not movers:
        evidence_line = "No structural rule clears the cutoff for this pattern."
    else:
        evidence_line = ", then ".join(stage_phrase(stage) for stage in movers)
        evidence_line = evidence_line[0].upper() + evidence_line[1:] + "."
        if passed_over:
            count = "One" if passed_over == 1 else str(passed_over)
            evidence_line += f" {count} other rule{'' if passed_over == 1 else 's'} scored lower."
    if winning_stage is None:
        weigh_line = f"No rule cleared the cutoff, so the score stays at <b>{base_score}</b>."
    else:
        weigh_line = (
            f"The strongest rule that cleared the cutoff wins: <b>{winning_stage.label}</b> "
            f"at <b>{format_score(winning_stage.candidate)}</b>, a <b>+{lift:.2f}</b> lift on the same baseline."
        )

    # One click advances both lanes, so every step is a direct baseline-vs-origin-aware comparison.
    steps = list(case["steps"])
    steps[2] = (
        steps[2][0],
        [
            (
                "base",
                f"Measures spelling, sound, overlap, order and prefix, then keeps the strongest: <b>{base_score}</b>.",
            ),
            ("aware", evidence_line),
        ],
    )
    steps[3] = (
        steps[3][0],
        [
            ("base", "There is no structure step, so the raw string score stands."),
            ("aware", weigh_line),
        ],
    )
    steps[-1] = (
        "Decide",
        [
            ("base", f"<b>{base_score}</b> stays under the <b>{threshold}</b> cutoff. No match."),
            ("aware", f"<b>{smart_score}</b> clears it. Match, from the same starting score."),
        ],
    )
    step_key = "case_manual_step"
    st.session_state.setdefault(step_key, 0)
    current_step = max(0, min(len(steps) - 1, int(st.session_state[step_key])))

    # Both lanes share this row grid, so the difference between them is what occupies each row.
    row_name, row_word, row_hub, row_join, row_score = 9, 24, 42, 65, 87
    tokens_a = list(case["tokens_a"])
    tokens_b = list(case["tokens_b"])

    def token_columns(count_a: int, count_b: int, start: float = 8.0, end: float = 90.0) -> tuple[list[float], list[float]]:
        """Lay every word circle on one pitch, with a single empty slot separating the two names.

        Spacing a group at a time makes the gaps differ whenever the names have different word
        counts, so both lanes share this grid instead and the circles line up column by column.
        """
        slots = count_a + count_b + 1
        pitch = (end - start) / (slots - 1)
        columns = [start + pitch * index for index in range(slots)]
        return columns[:count_a], columns[count_a + 1 :]

    x_words_a, x_words_b = token_columns(len(tokens_a), len(tokens_b))
    x_name_a = sum(x_words_a) / len(x_words_a)
    x_name_b = sum(x_words_b) / len(x_words_b)
    # The hub column is the canvas centre line, so the ledger on its left and the evidence
    # card on its right balance around the same axis in both lanes.
    x_hub, x_old, x_new = 50, 29, 71
    # The ledger fills the band between the word row and the score row on the left flank,
    # so it never runs into the score circles below it.
    # Anchored from the lane's left edge rather than centred, so a narrower lane cannot
    # push the card off the canvas.
    x_ledger, y_ledger = 2, 38

    def state(reveal: int) -> str:
        if current_step < reveal:
            return "pending"
        return "now" if current_step == reveal else "done"

    def wire(reveal: int, path: str, extra: str = "", persist: bool = False, arrow: str = "") -> str:
        if current_step < reveal:
            status = ""
        elif persist or current_step > reveal:
            status = "on"
        else:
            status = "live"
        marker = f' marker-end="url(#{arrow})"' if arrow and current_step >= reveal else ""
        return f'<path class="gw-wire {extra} {status}" d="{path}"{marker} />'

    def tag(reveal: int, label: str, x: float, y: float) -> str:
        status = "on" if current_step == reveal else ""
        return f'<div class="gw-tag {status}" style="left: {x}%; top: {y}%;">{escape(label)}</div>'

    def node(
        reveal: int,
        x: float,
        y: float,
        cap: str,
        *,
        kind: str = "",
        tone: str = "",
        sub: str = "",
        below: str = "",
        readout: str = "",
        note: str = "",
        badge: tuple[str, str] | None = None,
    ) -> str:
        cap_class = "gw-orb-num" if kind == "score" else "gw-orb-cap"
        inner = f'<span class="{cap_class}">{escape(cap)}</span>'
        if sub:
            inner += f'<span class="gw-orb-sub">{escape(sub)}</span>'
        parts = [f'<div class="gw-orb">{inner}</div>']
        if below:
            parts.append(f'<div class="gw-cap">{escape(below)}</div>')
        if badge:
            parts.append(f'<div class="gw-delta{badge[1]}">{escape(badge[0])}</div>')
        if readout:
            parts.append(readout)
        if note:
            parts.append(f'<div class="gw-note">{escape(note)}</div>')
        fit = ""
        if kind == "tok":
            fit = "longer" if len(cap) > 11 else "long" if len(cap) > 7 else ""
        classes = " ".join(part for part in ("gw-node", kind, tone, fit, state(reveal)) if part)
        return f'<div class="{classes}" style="left: {x}%; top: {y}%;">{"".join(parts)}</div>'

    def meter(key: str, value: float) -> str:
        return (
            '<div class="gw-meter">'
            f'<span class="gw-meter-key">{escape(key)}</span>'
            f'<span class="gw-meter-track"><span class="gw-meter-fill" style="width: {int(round(value * 100))}%;"></span></span>'
            f'<span class="gw-meter-val">{format_score(value)}</span>'
            "</div>"
        )

    def fact(tone: str, text: str) -> str:
        return f'<div class="gw-fact {tone}">{escape(text)}</div>'

    def fact_pair(tone: str, pairing: str, reason: str) -> str:
        return (
            f'<div class="gw-fact {escape(tone)}"><div>'
            f"<div>{escape(pairing)}</div>"
            f'<div class="gw-fact-why">{escape(reason)}</div>'
            "</div></div>"
        )

    ROLE_WORDS = {
        "given": "given name",
        "family": "family name",
        "marker": "marker",
        "particle": "particle",
        "initial": "given name",
    }

    def alignment_reason(token_a: str, token_b: str, role: str) -> str:
        """Say what makes these two words the same thing, from the spellings themselves."""
        left, right = normalize_name(token_a), normalize_name(token_b)
        noun = ROLE_WORDS.get(role, "name part")
        if left == right:
            return f"identical {noun}"
        if role == "marker":
            # b. is short for bin, which is the same son-of marker as ibn.
            return "same marker, written short"
        if len(left) == 1 or len(right) == 1:
            short, long = (left, right) if len(left) == 1 else (right, left)
            if long.startswith(short):
                return f"initial for the {noun}"
            return f"abbreviated {noun}"
        if jellyfish.metaphone(left) == jellyfish.metaphone(right):
            return "same sound, different spelling"
        if _consonants(left) == _consonants(right):
            return "same consonants, vowels differ"
        similarity = jellyfish.jaro_winkler_similarity(left, right)
        return f"close spelling ({similarity:.2f})"

    def readout(title: str, body: str) -> str:
        return f'<div class="gw-readout"><div class="gw-readout-title">{escape(title)}</div>{body}</div>'

    # ── score ledger ─────────────────────────────────────────────────────
    # Scores in this problem all sit in a narrow band, so the bars are zoomed to it.
    def step_row(score: str, why: str, outcome: str, tone: str = "") -> str:
        return (
            f'<div class="gw-step {escape(tone)}">'
            f'<span class="gw-step-score">{escape(score)}</span>'
            "<div>"
            f'<div class="gw-step-why">{escape(why)}</div>'
            f'<div class="gw-step-out">{escape(outcome)}</div>'
            "</div>"
            "</div>"
        )

    def ledger(reveal: int, variant: str, rows: str, foot_key: str, foot_value: str) -> str:
        status = "on" if current_step >= reveal else ""
        return (
            f'<div class="gw-ledger {escape(variant)} {status}" '
            f'style="left: {x_ledger}%; top: {y_ledger}%;">'
            '<span class="gw-ledger-title">score ledger</span>'
            f"{rows}"
            '<div class="gw-ledger-foot">'
            f'<span class="gw-ledger-foot-key">{escape(foot_key)}</span>'
            f'<span class="gw-ledger-foot-val">{escape(foot_value)}</span>'
            "</div>"
            "</div>"
        )

    def verdict(reveal: int, score: str, call: str, tone: str) -> str:
        if current_step < reveal:
            score, call, tone = "--", "pending", "wait"
        return (
            f'<div class="gw-verdict {tone}">'
            f'<div class="gw-verdict-score">{escape(score)}</div>'
            f'<div class="gw-verdict-call">{escape(call)}</div>'
            "</div>"
        )

    def branch_wires(reveal: int, x_from: float, x_targets: list[int]) -> str:
        return "".join(
            wire(reveal, f"M{x_from} {row_name} C{x_from} {row_name + 8} {x} {row_name + 12} {x} {row_word}")
            for x in x_targets
        )

    def funnel_wires(reveal: int) -> str:
        return "".join(
            wire(reveal, f"M{x} {row_word} C{x} {row_word + 7} {x_hub} {row_hub - 7} {x_hub} {row_hub}")
            for x in x_words_a + x_words_b
        )

    def bond_wires(reveal: int) -> str:
        wires = []
        for index_a, index_b, tone in case["bonds"]:
            x_a = x_words_a[index_a]
            x_b = x_words_b[index_b]
            height = 16 + min(index_a, index_b) * 2.4
            wires.append(wire(reveal, f"M{x_a} {row_word} C{x_a} {height} {x_b} {height} {x_b} {row_word}", f"bond {tone}", persist=True))
        return "".join(wires)

    def stage_outcome(stage) -> str:
        delta = stage.running - stage.before
        if stage.status == "adopted":
            return f"+{delta:.2f} on the score"
        if stage.status == "confirmed":
            return "same score, but confirms the match"
        return "lower than the score already held"

    baseline_ledger_rows = step_row(
        base_score, "plain string similarity", f"starting score, {threshold} cutoff"
    ) + step_row("--", "no structural rule to apply", "nothing else runs here")

    # Only the rules that actually moved the score, so the column reads straight down as
    # the score climbing. Rules that scored lower are counted in the step caption instead.
    aware_rows = [step_row(base_score, "plain string similarity", "identical starting score")]
    for stage in movers:
        aware_rows.append(
            step_row(
                format_score(stage.candidate),
                stage_reason(stage),
                stage_outcome(stage),
                "up" if stage.running > stage.before else "",
            )
        )
    if not movers:
        aware_rows.append(
            step_row("--", "no rule clears the cutoff", "the baseline score stands")
        )

    # ── baseline lane ────────────────────────────────────────────────────
    # All five measures, because the baseline score is the strongest of them and the
    # readout has to be able to show where that number came from.
    baseline_words = readout(
        "generic similarity",
        meter("spelling", baseline.ratio_score)
        + meter("sound", baseline.metaphone_score)
        + meter("overlap", baseline.token_set_score)
        + meter("order", baseline.token_sort_score)
        + meter("prefix", baseline.jaro_winkler_score)
        + f'<div class="gw-readout-note">strongest of the five &rarr; {base_score}</div>',
    )
    baseline_lane = f"""
        <div class="gw-lane base">
            <div class="gw-lane-head">
                <div>
                    <div class="gw-lane-eyebrow">Lane 01 · string similarity</div>
                    <div class="gw-lane-title">Baseline</div>
                </div>
                {verdict(4, base_score, decision_label(baseline.decision), "no")}
            </div>
            <div class="gw-legend"><span class="text">text</span></div>
            <div class="gw-canvas">
                <svg class="gw-wires" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
                    <defs>
                        <marker id="gw-arrow-base" viewBox="0 0 10 8" refX="9" refY="4"
                            markerWidth="7" markerHeight="6" orient="auto-start-reverse" markerUnits="strokeWidth">
                            <path d="M0 0 L10 4 L0 8 z" fill="#64748b" />
                        </marker>
                    </defs>
                    {branch_wires(1, x_name_a, x_words_a)}
                    {branch_wires(1, x_name_b, x_words_b)}
                    {funnel_wires(2)}
                    {wire(4, f"M{x_hub} {row_hub} C{x_hub - 7} {row_hub + 8} {x_old} {row_join - 6} {x_old} {row_score}")}
                    {wire(4, f"M{x_old + 7.5} {row_score} L{x_new - 7.5} {row_score}", "lift", arrow="gw-arrow-base")}
                </svg>
                {tag(1, ":TOKENIZES", x_name_a, row_name + 8)}
                {tag(1, ":TOKENIZES", x_name_b, row_name + 8)}
                {tag(2, ":COMPARED_AS_TEXT", x_hub, row_hub - 9)}
                {tag(4, "no change", x_hub, row_score - 4.5)}
                {ledger(2, "base", baseline_ledger_rows, "final", base_score)}

                {node(0, x_name_a, row_name, name_a, kind="name", tone="steel", sub="name 1",
                      note="The baseline normalizes the text and stops there.")}
                {node(0, x_name_b, row_name, name_b, kind="name", tone="steel", sub="name 2",
                      note="The baseline normalizes the text and stops there.")}
                {"".join(
                    node(1, x, row_word, word, kind="tok", tone="steel", below="text",
                         note="The baseline has no idea what part of the name this is.")
                    for x, (word, _role) in zip(x_words_a, tokens_a)
                )}
                {"".join(
                    node(1, x, row_word, word, kind="tok", tone="steel", below="text",
                         note="The baseline has no idea what part of the name this is.")
                    for x, (word, _role) in zip(x_words_b, tokens_b)
                )}
                {node(2, x_hub, row_hub, "Similarity", kind="hub", tone="steel", readout=baseline_words,
                      note="Four generic string measures, averaged over all seven words at once.")}
                {node(3, x_hub, row_join, "—", kind="hub ghost",
                      readout=readout("structure step", fact("steel", "not performed")),
                      note="The baseline has no stage that reads name structure. This is the gap.")}
                {node(4, x_old, row_score, base_score, kind="score", tone="steel", sub="baseline",
                      below="raw string score", note=f"Below the {threshold} match cutoff.")}
                {node(4, x_new, row_score, base_score, kind="score", tone="no", sub="final",
                      badge=("no rules applied", " flat"),
                      note="Nothing was learned between the two scores, so the answer stands: no match.")}
            </div>
        </div>
    """

    # ── origin-aware lane ────────────────────────────────────────────────
    def fact_list(items: list[tuple[str, str]]) -> str:
        return "".join(fact(tone, text) for tone, text in items)

    fold_readout = readout(
        str(case["fold_title"]),
        fact_list(case["fold_facts"]),
    )
    # Each aligned pair carries the reason it counts as the same thing, read left to right
    # in the order the words appear in name 1.
    align_readout = readout(
        "role alignment",
        "".join(
            fact_pair(
                tone,
                f"{tokens_a[index_a][0]} ⟷ {tokens_b[index_b][0]}",
                alignment_reason(tokens_a[index_a][0], tokens_b[index_b][0], tone),
            )
            for index_a, index_b, tone in sorted(case["bonds"])
        ),
    )
    role_notes = {
        "given": "Given name. Compared only against the other name's given name.",
        "initial": "Initial. Checked as evidence for a fuller name part.",
        "marker": "Patronymic marker. It signals a relationship, not an identity.",
        "particle": "Family-name particle. It carries no identity of its own.",
        "family": "Family name. The strongest identity signal in the pair.",
    }
    legend_roles = []
    for _word, role in tokens_a + tokens_b:
        if role not in legend_roles:
            legend_roles.append(role)
    legend = "".join(f'<span class="{escape(role)}">{escape(role)}</span>' for role in legend_roles)
    aware_lane = f"""
        <div class="gw-lane aware">
            <div class="gw-lane-head">
                <div>
                    <div class="gw-lane-eyebrow">Lane 02 · name structure</div>
                    <div class="gw-lane-title">Origin-aware</div>
                </div>
                {verdict(4, smart_score, decision_label(smart.decision), "yes")}
            </div>
            <div class="gw-legend">
                {legend}
            </div>
            <div class="gw-canvas">
                <svg class="gw-wires" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
                    <defs>
                        <marker id="gw-arrow-aware" viewBox="0 0 10 8" refX="9" refY="4"
                            markerWidth="7" markerHeight="6" orient="auto-start-reverse" markerUnits="strokeWidth">
                            <path d="M0 0 L10 4 L0 8 z" fill="#059669" />
                        </marker>
                    </defs>
                    {branch_wires(1, x_name_a, x_words_a)}
                    {branch_wires(1, x_name_b, x_words_b)}
                    {funnel_wires(2)}
                    {wire(3, f"M{x_hub} {row_hub} L{x_hub} {row_join}")}
                    {bond_wires(3)}
                    {wire(4, f"M{x_hub} {row_join} C{x_hub - 7} {row_join + 6} {x_old} {row_join + 12} {x_old} {row_score}")}
                    {wire(4, f"M{x_old + 7.5} {row_score} L{x_new - 7.5} {row_score}", "lift", arrow="gw-arrow-aware")}
                </svg>
                {tag(1, ":HAS_ROLE", x_name_a, row_name + 8)}
                {tag(1, ":HAS_ROLE", x_name_b, row_name + 8)}
                {tag(2, ":FOLDS_INTO", x_hub, row_hub - 9)}
                {tag(4, f"+{lift:.2f}", x_hub, row_score - 4.5)}
                {ledger(2, "aware", "".join(aware_rows), "final", f"{smart_score}  (+{lift:.2f})")}

                {node(0, x_name_a, row_name, name_a, kind="name", sub="name 1",
                      note="The origin-aware matcher reads structure before it compares anything.")}
                {node(0, x_name_b, row_name, name_b, kind="name", sub="name 2",
                      note="The origin-aware matcher reads structure before it compares anything.")}
                {"".join(
                    node(1, x, row_word, word, kind="tok", tone=role, below=role, note=role_notes.get(role, "Name-structure role."))
                    for x, (word, role) in zip(x_words_a, tokens_a)
                )}
                {"".join(
                    node(1, x, row_word, word, kind="tok", tone=role, below=role, note=role_notes.get(role, "Name-structure role."))
                    for x, (word, role) in zip(x_words_b, tokens_b)
                )}
                {node(2, x_hub, row_hub, "Rule", kind="hub", tone="marker", readout=fold_readout,
                      note="The matcher applies the structural rule for this name pattern.")}
                {node(3, x_hub, row_join, "Align", kind="hub", tone="given", readout=align_readout,
                      note="Like is compared with like, so a matching family name counts far more than a matching word.")}
                {node(4, x_old, row_score, base_score, kind="score", tone="steel", sub="baseline",
                      below="same starting score", note="The origin-aware matcher starts from the identical baseline score.")}
                {node(4, x_new, row_score, smart_score, kind="score", tone="yes", sub="final",
                      badge=(f"+{lift:.2f} from structure", ""),
                      note=f"Rule applied: {rule_label(smart.rule)}. {smart.explanation}")}
            </div>
        </div>
    """

    step_title, lines = steps[current_step]
    rail = "".join(
        f'<i class="{"now" if index == current_step else "on" if index < current_step else ""}"></i>'
        for index in range(len(steps))
    )
    lane_names = {"base": "baseline", "aware": "origin-aware", "both": "both matchers"}
    narration = "".join(
        f'<div class="gw-say {lane}">'
        f'<span class="gw-say-tag">{escape(lane_names[lane])}</span>'
        f'<span class="gw-say-copy">{copy}</span>'
        "</div>"
        for lane, copy in lines
    )

    top = st.columns([4, 3.2, 4], gap="small")
    with top[0]:
        st.markdown(
            f'<div class="gw-pair"><div class="gw-pair-label">Name 1</div>'
            f'<div class="gw-pair-value">{escape(name_a)}</div></div>',
            unsafe_allow_html=True,
        )
    with top[1]:
        st.markdown(
            f'<div class="gw-console">'
            f'<div class="gw-console-step">STEP {current_step + 1:02d} / {len(steps):02d}</div>'
            f'<div class="gw-console-title">{escape(step_title)}</div></div>',
            unsafe_allow_html=True,
        )
        buttons = st.columns(3, gap="small")
        with buttons[0]:
            if st.button("Back", key="case_previous_step", width="stretch", disabled=current_step == 0):
                st.session_state[step_key] = current_step - 1
                st.rerun()
        with buttons[1]:
            if st.button("Next step", key="case_next_step", width="stretch", disabled=current_step == len(steps) - 1):
                st.session_state[step_key] = current_step + 1
                st.rerun()
        with buttons[2]:
            if st.button("Restart", key="case_reset_step", width="stretch"):
                st.session_state[step_key] = 0
                st.rerun()
        st.markdown(f'<div class="gw-rail">{rail}</div>', unsafe_allow_html=True)
    with top[2]:
        st.markdown(
            f'<div class="gw-pair b"><div class="gw-pair-label">Name 2</div>'
            f'<div class="gw-pair-value">{escape(name_b)}</div></div>',
            unsafe_allow_html=True,
        )

    shell = f"""
        <div class="gw-shell">
            <div class="gw-narrate">{narration}</div>
            <div class="gw-lanes">{baseline_lane}{aware_lane}</div>
        </div>
    """
    # Streamlit reads indented lines as a code fence, so hand it one flat line of markup.
    st.markdown(flatten_html(shell), unsafe_allow_html=True)


NAV_ITEMS = {
    "overview": "Overview",
    "case_study": "How It Works",
    "matcher": "Matcher",
    "conventions": "Origins",
    "evaluation": "Evaluation",
}


def query_value(name: str, default: str) -> str:
    value = st.query_params.get(name, default)
    if isinstance(value, list):
        return value[0] if value else default
    return value


def selected_view() -> str:
    view = query_value("view", "overview").lower()
    return view if view in NAV_ITEMS else "overview"


LOGO_PATH = Path("assets/logo.png")


@st.cache_data
def load_logo_data_uri() -> str:
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def render_top_nav(active_view: str) -> None:
    nav_links = "".join(
        f'<a class="nav-link {"active" if key == active_view else ""}" href="/?view={key}" target="_self">{escape(label)}</a>'
        for key, label in NAV_ITEMS.items()
    )
    logo_uri = load_logo_data_uri()
    st.markdown(
        f"""
        <div class="top-nav">
            <a class="nav-brand" href="/?view=overview" target="_self">
                <div class="nav-logo">
                    <img src="{logo_uri}" alt="Logo" />
                </div>
                <div class="nav-title">Name-Origin ER</div>
            </a>
            <div class="nav-links">
                {nav_links}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="hero-topline" style="justify-content: flex-end;">
                <div class="status-chip">Interactive prototype</div>
            </div>
            <div class="hero-grid" style="grid-template-columns: 1fr;">
                <div>
                    <div class="hero-title">Name Origin Intelligence</div>
                    <p class="hero-copy">
                        Compare a standard name-matching baseline with an origin-aware matcher
                        that explains how initials, particles, token order, nicknames, and
                        transliteration affect the final match decision.
                    </p>
                    <div class="pill-row">
                        <a class="pill" href="/?view=case_study" target="_self">How it works</a>
                        <a class="pill" href="/?view=matcher" target="_self">Specific name-pattern reasoning</a>
                        <a class="pill" href="/?view=matcher" target="_self">Gray-zone escalation</a>
                        <a class="pill" href="/?view=evaluation" target="_self">Dataset-level evaluation</a>
                    </div>
                    <div class="hero-actions">
                        <a class="hero-button secondary" href="/?view=evaluation" target="_self">View metrics</a>
                        <a class="hero-button primary" href="/?view=case_study" target="_self">See how it works -></a>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_demo_flow() -> None:
    flow_steps = [
        (
            "Names enter",
            "The user supplies two records or picks a prepared scenario.",
        ),
        (
            "Baseline scores",
            "A general matcher compares spelling, shared tokens, order, and sound-like similarity.",
        ),
        (
            "Structure adjusts",
            "The origin-aware layer detects initials, particles, order, transliteration, and surname-only traps.",
        ),
        (
            "Evidence explains",
            "The app shows the final decision, score movement, reviewer, and evidence used for the call.",
        ),
    ]
    cards = []
    for index, (title, body) in enumerate(flow_steps, start=1):
        cards.append(
            '<div class="flow-card">'
            f'<div class="flow-index">{index}</div>'
            f'<div class="flow-title">{escape(title)}</div>'
            f'<div class="flow-copy">{escape(body)}</div>'
            "</div>"
        )
    st.markdown(
        f"""
        <div class="section-label">Demo Flow</div>
        <div class="section-subtitle">
            A customer can follow the full decision path from raw names to auditable recommendation.
        </div>
        <div class="demo-flow">{''.join(cards)}</div>
        """,
        unsafe_allow_html=True,
    )





def display_dataset_label(label: str) -> str:
    return label.replace("Week 6 scaled synthetic benchmark", "Scaled synthetic benchmark")


def family_display_name(family: str) -> str:
    return family.replace("_", " ").title()


def metric_row_from_metrics(label: str, metrics) -> dict[str, object]:
    return {
        "Dataset": label,
        "Precision": metrics.precision,
        "Recall": metrics.recall,
        "F1": metrics.f1,
        "Accuracy": metrics.accuracy,
        "TP": metrics.tp,
        "FP": metrics.fp,
        "TN": metrics.tn,
        "FN": metrics.fn,
    }


def render_metric_tables(baseline_rows: list[dict[str, object]], smart_rows: list[dict[str, object]]) -> None:
    formatted_baseline = [
        {key: (format_score(value) if isinstance(value, float) else value) for key, value in row.items()}
        for row in baseline_rows
    ]
    formatted_smart = [
        {key: (format_score(value) if isinstance(value, float) else value) for key, value in row.items()}
        for row in smart_rows
    ]
    metric_col_a, metric_col_b = st.columns(2)
    with metric_col_a:
        st.caption("Origin-blind baseline")
        st.dataframe(formatted_baseline, hide_index=True, width="stretch")
    with metric_col_b:
        st.caption("Origin-aware matcher")
        st.dataframe(formatted_smart, hide_index=True, width="stretch")


def render_tiebreaker_panel(decision) -> None:
    badge = "Escalated" if decision.escalated else "Not escalated"
    final_label = "Match" if decision.decision else "No match"
    reviewer = "Local Ollama" if decision.reviewer == "ollama" else "Deterministic rules"
    evidence_items = "".join(f"<li>{escape(item)}</li>" for item in decision.evidence)
    st.markdown(
        f"""
        <div class="tiebreaker-card">
            <div class="tiebreaker-header">
                <div>
                    <div class="tiebreaker-title">Gray-Zone Tiebreaker</div>
                    <div class="tiebreaker-subtitle">
                        Escalates ambiguous scores for an additional review step before presenting the final recommendation.
                    </div>
                </div>
                <div class="tiebreaker-badge">{escape(badge)}</div>
            </div>
            <div class="tiebreaker-metrics">
                <div class="tiebreaker-metric">
                    <div class="tiebreaker-metric-label">Reviewer</div>
                    <div class="tiebreaker-metric-value">{escape(reviewer)}</div>
                </div>
                <div class="tiebreaker-metric">
                    <div class="tiebreaker-metric-label">Model</div>
                    <div class="tiebreaker-metric-value">{escape(decision.model)}</div>
                </div>
                <div class="tiebreaker-metric">
                    <div class="tiebreaker-metric-label">Gray-zone band</div>
                    <div class="tiebreaker-metric-value">{LOWER_GRAY_ZONE:.2f}-{UPPER_GRAY_ZONE:.2f}</div>
                </div>
                <div class="tiebreaker-metric">
                    <div class="tiebreaker-metric-label">Recommendation</div>
                    <div class="tiebreaker-metric-value">{escape(final_label)}</div>
                </div>
                <div class="tiebreaker-metric">
                    <div class="tiebreaker-metric-label">Final score</div>
                    <div class="tiebreaker-metric-value">{decision.score:.2f}</div>
                </div>
                <div class="tiebreaker-metric">
                    <div class="tiebreaker-metric-label">Latency</div>
                    <div class="tiebreaker-metric-value">{decision.latency_ms:.3f} ms</div>
                </div>
                <div class="tiebreaker-metric">
                    <div class="tiebreaker-metric-label">Est. cost</div>
                    <div class="tiebreaker-metric-value">${decision.estimated_cost_usd:.2f}</div>
                </div>
            </div>
            <div class="explain">{escape(decision.explanation)}</div>
            <div class="mini-title" style="margin-top: 14px;">Evidence reviewed</div>
            <ul class="evidence-list">{evidence_items}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_cultural_awareness_examples() -> None:
    st.markdown('<div class="section-label">Cultural Awareness Examples</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">Multiple examples where the origin-aware matcher fixes or improves the baseline by using name structure instead of surface similarity alone.</div>',
        unsafe_allow_html=True,
    )
    cards = []
    fixed_count = 0
    moved_count = 0
    for title, name_a, name_b, expected, note in CULTURAL_AWARENESS_EXAMPLES:
        baseline = score_pair(name_a, name_b)
        smart = score_pair_convention_aware(name_a, name_b)
        delta = smart.score - baseline.score
        if abs(delta) >= 0.005:
            moved_count += 1
        baseline_correct = baseline.decision == expected
        smart_correct = smart.decision == expected
        if smart_correct and not baseline_correct:
            fixed_count += 1
            improvement = "Fixed the decision"
        elif expected and smart.score > baseline.score:
            improvement = "Raised a true match"
        elif not expected and smart.score < baseline.score:
            improvement = "Reduced a false-match risk"
        else:
            improvement = "Added structural explanation"
        cards.append(
            '<div class="culture-example-card">'
            f'<div class="culture-example-title">{escape(title)}</div>'
            f'<div class="culture-example-names">{escape(name_a)} vs {escape(name_b)}</div>'
            '<div class="culture-example-scores">'
            '<div class="culture-example-score">'
            '<div class="culture-example-label">Baseline</div>'
            f'<div class="culture-example-value">{escape(decision_label(baseline.decision))} · {format_score(baseline.score)}</div>'
            "</div>"
            '<div class="culture-example-score">'
            '<div class="culture-example-label">Aware</div>'
            f'<div class="culture-example-value">{escape(decision_label(smart.decision))} · {format_score(smart.score)}</div>'
            "</div>"
            '<div class="culture-example-score">'
            '<div class="culture-example-label">Expected</div>'
            f'<div class="culture-example-value">{escape(decision_label(expected))}</div>'
            "</div>"
            '<div class="culture-example-score">'
            '<div class="culture-example-label">Movement</div>'
            f'<div class="culture-example-value">{score_delta_text(delta)}</div>'
            "</div>"
            "</div>"
            f'<div class="culture-example-improvement">{escape(improvement)} using {escape(rule_label(smart.rule))}</div>'
            f'<div class="culture-example-note">{escape(note)}</div>'
            "</div>"
        )
    st.markdown(
        f"""
        <div class="winner">
            Cultural Awareness summary: {moved_count} of {len(CULTURAL_AWARENESS_EXAMPLES)} examples show score movement, and {fixed_count} also flip an incorrect baseline decision.
        </div>
        <div class="culture-example-list">{''.join(cards)}</div>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Reviewing gray-zone pair...")
def cached_review_pair(name_a: str, name_b: str):
    return review_pair(name_a, name_b, log_path=None)


SCENARIO_CHIPS = {
    "Baseline miss: public nickname": "Nickname",
    "Baseline miss: Arabic cross-script": "Cross-script",
    "Baseline miss: Slavic patronymic initials": "Slavic",
    "Baseline miss: Middle Eastern structure": "Middle Eastern",
    "Baseline miss: South Indian initials": "South Indian",
    "Cultural awareness examples": "Cultural set",
}


def matcher_link(name_a: str, name_b: str) -> str:
    """URL that opens the Matcher with this pair already loaded."""
    return f"?view=matcher&a={quote(name_a)}&b={quote(name_b)}"


def consume_pair_query() -> None:
    """Load a pair passed in the URL (from an Origins or Overview card) into the workspace once."""
    incoming_a = query_value("a", "").strip()
    incoming_b = query_value("b", "").strip()
    if not incoming_a or not incoming_b:
        return
    token = f"{incoming_a}|{incoming_b}"
    if st.session_state.get("mx_loaded_token") == token:
        return
    st.session_state["mx_loaded_token"] = token
    st.session_state["mx_name_a"] = incoming_a
    st.session_state["mx_name_b"] = incoming_b
    st.session_state["mx_scenario"] = None


def structure_chips(name: str) -> str:
    detection = detect_convention(name)
    chips = [f'<span class="mx-struct-chip script">{escape(detection.dominant_script)}</span>']
    chips += [
        f'<span class="mx-struct-chip">{escape(rule_label(family))}</span>'
        for family in detection.detected_families
    ]
    if detection.needs_transliteration:
        chips.append('<span class="mx-struct-chip warn">needs transliteration</span>')
    return f'<div class="mx-struct">{"".join(chips)}</div>'


def render_name_pair_workspace() -> tuple[str, str, str | None]:
    consume_pair_query()
    first_key = next(iter(EXAMPLES))
    st.session_state.setdefault("mx_scenario", first_key)
    st.session_state.setdefault("mx_name_a", EXAMPLES[first_key][0])
    st.session_state.setdefault("mx_name_b", EXAMPLES[first_key][1])

    st.markdown(
        '<div class="mx-head">'
        '<span class="mx-head-title">Try a pair</span>'
        '<span class="mx-head-note">Pick a scenario, or type any two names. Results update as you type.</span>'
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="mx-eyebrow">Scenarios</div>', unsafe_allow_html=True)
    chip_cols = st.columns(len(SCENARIO_CHIPS), gap="small")
    for index, (scenario, short) in enumerate(SCENARIO_CHIPS.items()):
        with chip_cols[index]:
            is_active = st.session_state.get("mx_scenario") == scenario
            if st.button(
                short,
                key=f"mx_chip_{index}",
                width="stretch",
                type="primary" if is_active else "secondary",
            ):
                st.session_state["mx_name_a"] = EXAMPLES[scenario][0]
                st.session_state["mx_name_b"] = EXAMPLES[scenario][1]
                st.session_state["mx_scenario"] = scenario
                st.session_state.pop("mx_loaded_token", None)
                st.query_params.clear()
                st.query_params["view"] = "matcher"
                st.rerun()

    field_cols = st.columns([6, 1, 6], gap="small", vertical_alignment="center")
    # written before the text inputs so the swap can still rewrite their state this run
    with field_cols[1]:
        if st.button("⇄", key="mx_swap", width="stretch", help="Swap the two records"):
            st.session_state["mx_name_a"], st.session_state["mx_name_b"] = (
                st.session_state["mx_name_b"],
                st.session_state["mx_name_a"],
            )
            st.rerun()
    with field_cols[0]:
        name_a = st.text_input("First record", key="mx_name_a", placeholder="Anna van der Berg")
    with field_cols[2]:
        name_b = st.text_input("Second record", key="mx_name_b", placeholder="Anna Vanderberg")

    name_a, name_b = name_a.strip(), name_b.strip()
    if not name_a or not name_b:
        st.info("Enter both records to run the comparison.")
        st.stop()

    struct_cols = st.columns([6, 1, 6], gap="small")
    with struct_cols[0]:
        st.markdown(structure_chips(name_a), unsafe_allow_html=True)
    with struct_cols[2]:
        st.markdown(structure_chips(name_b), unsafe_allow_html=True)

    scenario = st.session_state.get("mx_scenario")
    if scenario and (name_a, name_b) != (EXAMPLES[scenario][0], EXAMPLES[scenario][1]):
        scenario = None
    return name_a, name_b, scenario


def threshold_track_html(baseline, smart) -> str:
    """One scale, two scores, one cutoff — the whole decision in a single graphic."""
    cutoff = baseline.threshold
    delta = smart.score - baseline.score
    low, high = sorted((baseline.score, smart.score))
    direction = "up" if delta >= 0 else "down"
    # A role guard can reject a pair whose score still sits above the cutoff, so the
    # pip alone would read as a match. Mark that case instead of letting it mislead.
    overridden = smart.decision != (smart.score >= smart.threshold)
    pip_tone = "override" if overridden else "" if smart.decision else "no"
    move_class = "moved" if delta > 0.005 else "dropped" if delta < -0.005 else ""
    move_text = score_delta_text(delta) if abs(delta) >= 0.005 else "no change"
    extra = ""
    if overridden:
        extra = (
            '<div class="mx-legend-item flagged"><span class="mx-legend-key">decision</span>'
            f'<span class="mx-legend-val">guard says {escape(decision_label(smart.decision).lower())}</span></div>'
        )
    elif baseline.decision != smart.decision:
        extra = (
            '<div class="mx-legend-item moved"><span class="mx-legend-key">decision</span>'
            f'<span class="mx-legend-val">{escape(decision_label(baseline.decision).lower())} &rarr; '
            f'{escape(decision_label(smart.decision).lower())}</span></div>'
        )
    return (
        '<div class="mx-track">'
        '<div class="mx-rail">'
        f'<div class="mx-delta {direction}" style="left: {low * 100:.1f}%; width: {(high - low) * 100:.1f}%;"></div>'
        f'<div class="mx-cut" style="left: {cutoff * 100:.1f}%;">'
        f'<span class="mx-cut-label">cutoff {format_score(cutoff)}</span></div>'
        f'<div class="mx-pip base" style="left: {baseline.score * 100:.1f}%;"></div>'
        f'<div class="mx-pip aware {pip_tone}" style="left: {smart.score * 100:.1f}%;"></div>'
        "</div>"
        '<div class="mx-scale"><span>0.00</span><span>1.00</span></div>'
        '<div class="mx-legend">'
        '<div class="mx-legend-item"><span class="mx-legend-key">baseline</span>'
        f'<span class="mx-legend-val">{format_score(baseline.score)}</span></div>'
        '<div class="mx-legend-item"><span class="mx-legend-key">origin-aware</span>'
        f'<span class="mx-legend-val">{format_score(smart.score)}</span></div>'
        f'<div class="mx-legend-item {move_class}"><span class="mx-legend-key">movement</span>'
        f'<span class="mx-legend-val">{escape(move_text)}</span></div>'
        f"{extra}"
        "</div>"
        "</div>"
    )


def reason_column_html(variant: str, tag: str, decision: bool, score: float, steps: list[tuple[str, str]]) -> str:
    rows = "".join(
        '<div class="mx-step">'
        f'<div class="mx-step-num">{index}</div>'
        f'<div><div class="mx-step-title">{escape(title)}</div>'
        f'<div class="mx-step-copy">{escape(body)}</div></div>'
        "</div>"
        for index, (title, body) in enumerate(steps, start=1)
    )
    return (
        f'<div class="mx-reason {variant}">'
        '<div class="mx-reason-head">'
        f'<span class="mx-reason-tag">{escape(tag)}</span>'
        f'<span class="mx-reason-score"><small>{escape(decision_label(decision))}</small>{format_score(score)}</span>'
        "</div>"
        f"{rows}</div>"
    )


def render_decision_review(baseline, smart, tiebreaker) -> None:
    changed = baseline.decision != smart.decision
    delta = smart.score - baseline.score

    if changed and abs(delta) >= 0.01:
        why = (
            f"Name structure changed the call from {decision_label(baseline.decision).lower()} "
            f"to {decision_label(smart.decision).lower()}."
        )
    elif changed:
        why = (
            "The score did not move, but a name-role guard changed the call from "
            f"{decision_label(baseline.decision).lower()} to {decision_label(smart.decision).lower()}."
        )
    elif abs(delta) >= 0.01:
        why = f"Both methods agree, but name structure moved the score by {delta:+.2f}."
    else:
        why = "Both methods agree on this pair, and name structure did not change the score."

    st.markdown(
        flatten_html(
            f"""
            <div class="mx-verdict {'yes' if tiebreaker.decision else 'no'}">
                <div class="mx-verdict-head">
                    <div>
                        <div class="mx-eyebrow">Recommendation</div>
                        <div class="mx-verdict-call">{escape(decision_label(tiebreaker.decision))}</div>
                        <div class="mx-verdict-why">{escape(why)}</div>
                    </div>
                    <div class="mx-rule">
                        <div class="mx-rule-label">Rule applied</div>
                        <div class="mx-rule-value">{escape(rule_label(smart.rule))}</div>
                    </div>
                </div>
                {threshold_track_html(baseline, smart)}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    reason_cols = st.columns(2, gap="medium")
    with reason_cols[0]:
        st.markdown(
            flatten_html(
                reason_column_html("base", "baseline", baseline.decision, baseline.score, baseline_steps(baseline))
            ),
            unsafe_allow_html=True,
        )
    with reason_cols[1]:
        st.markdown(
            flatten_html(
                reason_column_html("aware", "origin-aware", smart.decision, smart.score, convention_aware_steps(smart))
            ),
            unsafe_allow_html=True,
        )


def render_gray_zone_review(tiebreaker) -> None:
    reviewer = "Local Ollama" if tiebreaker.reviewer == "ollama" else "Deterministic rules"
    if tiebreaker.escalated:
        badge, copy = "Escalated", tiebreaker.explanation
    else:
        badge = "Not escalated"
        copy = (
            f"The origin-aware score sits outside the {LOWER_GRAY_ZONE:.2f}-{UPPER_GRAY_ZONE:.2f} "
            "gray zone, so no tiebreaker was needed."
        )
    st.markdown(
        flatten_html(
            f"""
            <div class="mx-gray {'on' if tiebreaker.escalated else ''}">
                <span class="mx-gray-badge">{escape(badge)}</span>
                <span class="mx-gray-copy">{escape(copy)}</span>
                <span class="mx-gray-meta">{escape(reviewer)} · {tiebreaker.latency_ms:.2f} ms · ${tiebreaker.estimated_cost_usd:.2f}</span>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
    with st.expander("Evidence the tiebreaker reviewed"):
        for item in tiebreaker.evidence:
            st.markdown(f"- {item}")


def render_live_matcher_tab() -> None:
    name_a, name_b, selected_scenario = render_name_pair_workspace()
    baseline = score_pair(name_a, name_b)
    smart = score_pair_convention_aware(name_a, name_b)
    tiebreaker = cached_review_pair(name_a, name_b)

    if selected_scenario == CULTURAL_AWARENESS_SCENARIO:
        render_cultural_awareness_examples()
        return

    render_decision_review(baseline, smart, tiebreaker)
    render_gray_zone_review(tiebreaker)


ORIGIN_CARDS = [
    (
        "Initials",
        "R. Madhavan",
        "Ranganathan Madhavan",
        "Treats a single-letter token as possible evidence for a fuller given name instead of penalizing the missing letters.",
    ),
    (
        "Surname particles",
        "Anna van der Berg",
        "Anna Vanderberg",
        "Handles particles like van, der, de, al, and von as surname structure, so spacing differences do not dominate the score.",
    ),
    (
        "Family-name order",
        "Xi Jinping",
        "Jinping Xi",
        "Checks whether the same name parts appear in family-name-first order before treating the reversed tokens as a mismatch.",
    ),
    (
        "Patronymic markers",
        "Mohammed bin Salman",
        "Mohamed b. Salman",
        "Recognizes markers like bin, ibn, bint, and bt as structural words around the name rather than unrelated extra tokens.",
    ),
    (
        "Transliteration",
        "Michael Jackson",
        "Майкл Джексон",
        "Detects script differences and compares romanized variants before deciding the names are unrelated.",
    ),
    (
        "Shared-surname guard",
        "John Smith",
        "Jane Smith",
        "Reduces false positives when the only strong overlap is a shared surname but the given names point to different records.",
    ),
    (
        "Spanish compound surnames",
        "Gabriel García Márquez",
        "Gabriel García",
        "Treats paternal and maternal surnames as separable tokens, so a dropped maternal surname does not read as a mismatch.",
    ),
    (
        "Hyphenated and multi-word surnames",
        "Maria Lopez-Garcia",
        "Maria Lopez Garcia",
        "Normalizes hyphen and spacing variants of a compound surname before comparing tokens.",
    ),
    (
        "Mononyms",
        "Sukarno",
        "Sukarno",
        "Recognizes single-token names instead of assuming a missing given or family name.",
    ),
    (
        "Chinese romanization variants",
        "Zhang Wei",
        "Chang Wei",
        "Accounts for differing romanization systems (Pinyin vs Wade-Giles) for the same underlying name.",
    ),
    (
        "Slavic patronymics",
        "Ivan Petrovich Sokolov",
        "Ivan Sokolov",
        "Treats a patronymic as an optional middle element rather than a missing or mismatched surname.",
    ),
    (
        "Nicknames and diminutives",
        "Robert Smith",
        "Bob Smith",
        "Matches informal given-name variants against formal records using a nickname mapping rather than string similarity alone.",
    ),
]


def render_convention_guide() -> None:
    roles = [
        (
            "",
            "Origin-blind baseline",
            "Compares every pair mostly the same way: spelling, shared words, word order, and pronunciation-like similarity.",
        ),
        (
            "aware",
            "Origin-aware matcher",
            "First detects the name pattern, then picks the rule that fits it. That can raise a true variant or lower a misleading same-surname match.",
        ),
        (
            "gray",
            "Gray-zone reviewer",
            "When the score is uncertain, the tiebreaker reviews the detected structure and explains the final call.",
        ),
    ]
    role_html = "".join(
        f'<div class="og-role {tone}"><div class="og-role-name">{escape(name)}</div>'
        f'<div class="og-role-copy">{escape(copy)}</div></div>'
        for tone, name, copy in roles
    )
    cards_html = "".join(
        f'<a class="og-card" href="{matcher_link(name_a, name_b)}" target="_self">'
        '<span class="og-run">&rarr;</span>'
        f'<div class="og-card-title">{escape(title)}</div>'
        '<div class="og-card-pair">'
        f'<span class="og-name">{escape(name_a)}</span>'
        '<span class="og-vs">vs</span>'
        f'<span class="og-name">{escape(name_b)}</span>'
        "</div>"
        f'<div class="og-card-copy">{escape(copy)}</div>'
        "</a>"
        for title, name_a, name_b, copy in ORIGIN_CARDS
    )
    st.markdown(
        flatten_html(
            f"""
            <div class="section-label">How name origins change the score</div>
            <div class="section-subtitle">
                The system does not label a person's background. It detects structural patterns in the two name
                strings and changes the comparison rule only when that pattern matters.
                Pick any pattern below to run it in the matcher.
            </div>
            <div class="og-roles">{role_html}</div>
            <div class="og-grid">{cards_html}</div>
            """
        ),
        unsafe_allow_html=True,
    )


def ev_metric_html(name: str, base_value: float, smart_value: float) -> str:
    return (
        '<div class="ev-metric">'
        '<div class="ev-metric-top">'
        f'<span class="ev-metric-name">{escape(name)}</span>'
        f'<span class="ev-metric-nums">{format_score(base_value)} &rarr; <b>{format_score(smart_value)}</b></span>'
        "</div>"
        f'<div class="ev-bar"><div class="ev-bar-fill base" style="width: {max(0.0, min(1.0, base_value)) * 100:.1f}%;"></div></div>'
        f'<div class="ev-bar"><div class="ev-bar-fill aware" style="width: {max(0.0, min(1.0, smart_value)) * 100:.1f}%;"></div></div>'
        "</div>"
    )


def ev_count_html(label: str, base_value: int, smart_value: int, lower_is_better: bool) -> str:
    move = smart_value - base_value
    if move == 0:
        tone, text = "flat", "no change"
    else:
        improved = move < 0 if lower_is_better else move > 0
        tone = "good" if improved else "bad"
        text = f"{move:+,}"
    return (
        "<div>"
        f'<div class="ev-count-label">{escape(label)}</div>'
        f'<div class="ev-count-value">{smart_value:,}</div>'
        f'<div class="ev-count-move {tone}">{escape(text)}</div>'
        "</div>"
    )


def evaluation_kpi_strip_html(impact_rows: list[dict[str, object]]) -> str:
    if not impact_rows:
        return ""
    primary = next((row for row in impact_rows if row["Dataset"] == "Week 6 scaled synthetic benchmark"), impact_rows[0])
    baseline = primary["Baseline"]
    smart = primary["Origin-aware"]
    return (
        '<div class="ev-kpis">'
        '<div class="ev-kpi">'
        '<div class="ev-kpi-label">Name pairs evaluated</div>'
        f'<div class="ev-kpi-value">{int(primary["Rows"]):,}</div>'
        '<div class="ev-kpi-note">full benchmark</div>'
        "</div>"
        '<div class="ev-kpi">'
        '<div class="ev-kpi-label">F1 lift</div>'
        f'<div class="ev-kpi-value">{point_text(float(primary["F1 Lift"]))}</div>'
        f'<div class="ev-kpi-note">{percent_text(baseline.f1)} -> {percent_text(smart.f1)}</div>'
        "</div>"
        '<div class="ev-kpi">'
        '<div class="ev-kpi-label">Accuracy lift</div>'
        f'<div class="ev-kpi-value">{point_text(float(primary["Accuracy Lift"]))}</div>'
        f'<div class="ev-kpi-note">{percent_text(baseline.accuracy)} -> {percent_text(smart.accuracy)}</div>'
        "</div>"
        '<div class="ev-kpi">'
        '<div class="ev-kpi-label">Baseline misses recovered</div>'
        f'<div class="ev-kpi-value">{int(primary["Recovered Positives"]):,}</div>'
        '<div class="ev-kpi-note">true matches baseline missed</div>'
        "</div>"
        '<div class="ev-kpi">'
        '<div class="ev-kpi-label">False matches caught</div>'
        f'<div class="ev-kpi-value">{int(primary["Corrected False Matches"]):,}</div>'
        '<div class="ev-kpi-note">baseline match calls corrected</div>'
        "</div>"
        '<div class="ev-kpi">'
        '<div class="ev-kpi-label">Errors reduced</div>'
        f'<div class="ev-kpi-value">{signed_int_text(int(primary["Errors Reduced"]))}</div>'
        '<div class="ev-kpi-note">fewer wrong calls</div>'
        "</div>"
        "</div>"
    )


def render_evaluation_tab(
    baseline_rows: list[dict[str, object]],
    smart_rows: list[dict[str, object]],
    impact_rows: list[dict[str, object]],
) -> None:
    smart_by_dataset = {row["Dataset"]: row for row in smart_rows}
    cards = []
    for base in baseline_rows:
        dataset = base["Dataset"]
        smart = smart_by_dataset.get(dataset)
        if smart is None:
            continue
        rows = int(base["TP"]) + int(base["FP"]) + int(base["TN"]) + int(base["FN"])
        lift = float(smart["F1"]) - float(base["F1"])
        cards.append(
            '<div class="ev-card">'
            '<div class="ev-card-head">'
            f'<div><div class="ev-card-title">{escape(display_dataset_label(str(dataset)))}</div>'
            f'<div class="ev-card-rows">{rows:,} pairs</div></div>'
            f'<div class="ev-lift {"up" if lift >= 0.005 else "flat"}">'
            f'<div class="ev-lift-value">{lift:+.2f}</div>'
            '<div class="ev-lift-label">F1 lift</div></div>'
            "</div>"
            + ev_metric_html("Precision", float(base["Precision"]), float(smart["Precision"]))
            + ev_metric_html("Recall", float(base["Recall"]), float(smart["Recall"]))
            + ev_metric_html("F1", float(base["F1"]), float(smart["F1"]))
            + ev_metric_html("Accuracy", float(base["Accuracy"]), float(smart["Accuracy"]))
            + '<div class="ev-counts">'
            + ev_count_html("True pos", int(base["TP"]), int(smart["TP"]), lower_is_better=False)
            + ev_count_html("False pos", int(base["FP"]), int(smart["FP"]), lower_is_better=True)
            + ev_count_html("True neg", int(base["TN"]), int(smart["TN"]), lower_is_better=False)
            + ev_count_html("False neg", int(base["FN"]), int(smart["FN"]), lower_is_better=True)
            + "</div></div>"
        )

    st.markdown(
        flatten_html(
            f"""
            <div class="section-label">Dataset-level results</div>
            <div class="section-subtitle">
                Every dataset, baseline against origin-aware. The pale bar is the baseline; the coloured bar
                below it is the origin-aware matcher. Counts show the origin-aware value and how far it moved.
            </div>
            {evaluation_kpi_strip_html(impact_rows)}
            <div class="ev-grid">{''.join(cards)}</div>
            """
        ),
        unsafe_allow_html=True,
    )
    with st.expander("Raw metric tables"):
        render_metric_tables(baseline_rows, smart_rows)


def main() -> None:
    st.set_page_config(page_title="Name-Origin ER", layout="wide")
    apply_theme()
    active_view = selected_view()
    render_top_nav(active_view)
    baseline_rows, smart_rows, impact_rows, family_rows = load_metrics()

    if active_view == "overview":
        render_hero()
        render_impact_visuals(impact_rows, family_rows)
        render_demo_flow()
    elif active_view == "case_study":
        render_case_study_tab()
    elif active_view == "matcher":
        render_live_matcher_tab()
    elif active_view == "conventions":
        render_convention_guide()
    elif active_view == "evaluation":
        render_evaluation_tab(baseline_rows, smart_rows, impact_rows)


if __name__ == "__main__":
    main()
