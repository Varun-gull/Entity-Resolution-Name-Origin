"""Streamlit demo for the name-origin entity-resolution prototype."""

from __future__ import annotations

import base64
from collections import defaultdict
from html import escape
from pathlib import Path
from textwrap import dedent

import streamlit as st

from src.name_origin.baseline_matcher import normalize_name, score_pair
from src.name_origin.convention_aware_matcher import NICKNAMES, score_pair_convention_aware
from src.name_origin.convention_detector import detect_convention
from src.name_origin.evaluate_baseline import compute_metrics, read_name_pairs
from src.name_origin.evaluate_convention_aware import evaluate_rows as evaluate_smart_rows
from src.name_origin.llm_tiebreaker import LOWER_GRAY_ZONE, UPPER_GRAY_ZONE, review_pair
from src.name_origin.name_frequency_priors import describe_prior


EXAMPLES = {
    "Baseline miss: nickname variant": (
        "Robert Smith",
        "Bob Smith",
        "Baseline under-scores because Robert and Bob look different. The origin-aware matcher recognizes the nickname relationship and recovers the match.",
    ),
    "Baseline miss: initials expanded": (
        "S. Raman",
        "Sundar Raman",
        "Baseline is just below the match threshold because S. is short. The origin-aware matcher expands the initial pattern and recovers the match.",
    ),
    "Baseline miss: cross-script transliteration": (
        "Michael Jackson",
        "Майкл Джексон",
        "Baseline misses the match because the scripts differ. The origin-aware matcher checks transliteration aliases and recovers the match.",
    ),
    "Baseline false match: shared surname": (
        "John Smith",
        "Jane Smith",
        "Baseline over-trusts the shared surname Smith. The origin-aware matcher checks the given-name role and catches the false match.",
    ),
    "Cultural awareness examples": (
        "Aisha bint Khalid",
        "Aisha b. Khalid",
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
        "Middle Eastern: patronymic marker folded",
        "Aisha bint Khalid",
        "Aisha b. Khalid",
        True,
        "The matcher recognizes bint and b. as equivalent patronymic markers instead of treating the abbreviation as ordinary text noise.",
    ),
    (
        "Middle Eastern: patronymic marker variant",
        "Mohammed bin Salman",
        "Mohamed b. Salman",
        True,
        "The matcher reads bin and b. as the same marker role, then compares the surrounding name tokens directly.",
    ),
    (
        "Spanish: compound surname initial",
        "Lucia Moreno Castro",
        "Lucia M. Castro",
        True,
        "The matcher treats M. as an abbreviation inside a compound surname pattern instead of dropping the middle surname signal.",
    ),
    (
        "Hispanic: second surname dropped",
        "Maria Garcia Lopez",
        "Maria Garcia",
        True,
        "The matcher recognizes a compound surname pattern and treats the shorter record as a plausible partial form, not a totally different name.",
    ),
    (
        "Arabic particle: article folded",
        "Ahmed al Fayed",
        "Ahmed Fayed",
        True,
        "The matcher treats al as a surname particle, so the missing article adds evidence instead of creating confusion.",
    ),
    (
        "East Asian: family-name-first order",
        "Kim Min Jun",
        "Min Jun Kim",
        True,
        "The matcher checks whether the family name appears first in one record and last in another before judging the order difference.",
    ),
    (
        "Asian: romanization variant recovered",
        "Hsiao Ming",
        "Xiao Ming",
        True,
        "The matcher normalizes known romanization variants so Hsiao/Xiao is treated as a plausible same-name spelling.",
    ),
    (
        "South Indian: initial expanded",
        "S. Raman",
        "Sundar Raman",
        True,
        "The matcher treats S. as evidence for Sundar when the surname token also lines up, recovering a true match that the baseline misses.",
    ),
    (
        "Slavic: patronymic middle name optional",
        "Ivan Petrovich Sokolov",
        "Ivan Sokolov",
        True,
        "The matcher recognizes the middle patronymic as a name-role token that may be present in one source and omitted in another.",
    ),
    (
        "Asian: similar given-name separated",
        "Wang Fang",
        "Wang Fei",
        False,
        "The matcher catches that the shared Wang token is not enough when the given-name tokens Fang and Fei point to different records.",
    ),
]
CULTURAL_AWARENESS_SCENARIO = "Cultural awareness examples"


def apply_theme() -> None:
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
        div[data-testid="stMainBlockContainer"] div[data-testid="stVerticalBlock"] > div[data-testid="stElementContainer"]:first-child {
            margin-bottom: -16px;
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
        .case-stage {
            background:
                linear-gradient(180deg, #f6f8fb 0%, #eef3f7 100%);
            border: 1px solid #cfd8e3;
            border-radius: 24px;
            box-shadow: 0 24px 56px rgba(15, 23, 42, 0.10);
            min-height: calc(100vh - 120px);
            overflow: hidden;
            padding: 18px;
        }
        .case-stage-hero {
            align-items: center;
            display: grid;
            gap: 12px;
            grid-template-columns: minmax(0, 1fr) auto;
            margin-bottom: 12px;
        }
        .case-stage-kicker {
            color: #12824c;
            font-size: 0.68rem;
            font-weight: 950;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .case-stage-title {
            color: #0f172a;
            font-size: clamp(1.5rem, 2.8vw, 2.4rem);
            font-weight: 950;
            line-height: 1.05;
            margin-top: 6px;
        }
        .case-stage-copy {
            color: #5b6b80;
            font-size: 0.86rem;
            font-weight: 780;
            line-height: 1.45;
            margin-top: 8px;
            max-width: 700px;
        }
        .case-stage-badge {
            background: #ffffff;
            border: 1px solid #cfd8e3;
            border-radius: 999px;
            color: #2a3b4f;
            font-size: 0.72rem;
            font-weight: 950;
            padding: 8px 11px;
            white-space: nowrap;
        }
        .case-pair-ribbon {
            align-items: center;
            background: rgba(255, 255, 255, 0.84);
            border: 1px solid #dbe5f0;
            border-radius: 22px;
            display: grid;
            gap: 12px;
            grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
            margin-bottom: 18px;
            padding: 14px;
        }
        .case-pair-card {
            background: linear-gradient(180deg, #ffffff, #f8fbfd);
            border: 1px solid #d6deea;
            border-radius: 16px;
            min-height: 74px;
            padding: 12px 14px;
        }
        .case-pair-label {
            color: #6b7788;
            font-size: 0.66rem;
            font-weight: 950;
            letter-spacing: 0.07em;
            text-transform: uppercase;
        }
        .case-pair-value {
            color: #0f172a;
            font-size: 1.12rem;
            font-weight: 950;
            margin-top: 4px;
            overflow-wrap: anywhere;
        }
        .case-topbar {
            align-items: start;
            display: grid;
            gap: 12px;
            grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
            margin-bottom: 12px;
        }
        .case-topbar-center {
            min-width: 320px;
        }
        .case-topbar-title {
            color: #0f172a;
            font-size: 1.28rem;
            font-weight: 950;
            line-height: 1.08;
            margin-bottom: 10px;
            text-align: center;
        }
        .case-topbar-buttons {
            display: grid;
            gap: 8px;
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }
        .case-topbar-spacer {
            display: block;
            height: 18px;
            line-height: 18px;
        }
        .case-pair-question {
            background: #55c7f7;
            border-radius: 999px;
            color: #07111f;
            font-size: 0.76rem;
            font-weight: 950;
            padding: 9px 12px;
            text-align: center;
            white-space: nowrap;
        }
        .case-step-status {
            background: linear-gradient(180deg, #ffffff, #f5f8fb);
            border: 1px solid #d6deea;
            border-radius: 14px;
            color: #0f172a;
            font-size: 0.76rem;
            font-weight: 900;
            line-height: 1.3;
            margin: 8px auto 10px;
            max-width: 380px;
            padding: 9px 12px;
            text-align: center;
        }
        .case-step-status strong {
            color: #12824c;
            display: block;
            font-size: 0.64rem;
            letter-spacing: 0.08em;
            margin-bottom: 4px;
            text-transform: uppercase;
        }
        .case-live-note {
            background: linear-gradient(90deg, #0f172a, #1d4ed8);
            border-radius: 18px;
            color: #f8fbff;
            font-size: 0.95rem;
            font-weight: 900;
            line-height: 1.35;
            margin-bottom: 16px;
            padding: 14px 18px;
        }
        .diagram-split {
            background: #f8fbfd;
            border: 1px solid #d6deea;
            border-radius: 26px;
            display: grid;
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
            overflow: hidden;
            box-shadow: 0 24px 70px rgba(15, 23, 42, 0.12);
        }
        .diagram-panel {
            min-height: 1040px;
            padding: 22px;
            position: relative;
        }
        .diagram-panel + .diagram-panel {
            border-left: 1px solid #d6deea;
        }
        .diagram-panel.baseline {
            background:
                radial-gradient(circle at 1px 1px, rgba(151, 164, 183, 0.18) 1px, transparent 0),
                linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(248, 251, 253, 0.98));
            background-size: 20px 20px, auto;
        }
        .diagram-panel.aware {
            background:
                radial-gradient(circle at 1px 1px, rgba(151, 164, 183, 0.18) 1px, transparent 0),
                linear-gradient(180deg, rgba(250, 255, 252, 0.98), rgba(245, 251, 248, 0.98));
            background-size: 20px 20px, auto;
        }
        .diagram-title-row {
            align-items: start;
            display: grid;
            gap: 10px;
            grid-template-columns: minmax(0, 1fr) auto;
            margin-bottom: 18px;
        }
        .diagram-title {
            color: #0f172a;
            font-size: 1.35rem;
            font-weight: 950;
            line-height: 1.1;
        }
        .diagram-subtitle {
            color: #5f6f84;
            font-size: 0.84rem;
            font-weight: 800;
            line-height: 1.35;
            margin-top: 4px;
            max-width: 440px;
        }
        .diagram-result {
            background: #ffffff;
            border: 1px solid #d6deea;
            border-radius: 18px;
            min-width: 126px;
            padding: 10px 12px;
            text-align: right;
        }
        .diagram-result-score {
            color: #0f172a;
            font-size: 1.85rem;
            font-weight: 950;
            line-height: 1;
        }
        .diagram-result-call {
            border-radius: 999px;
            display: inline-flex;
            font-size: 0.72rem;
            font-weight: 950;
            margin-top: 7px;
            padding: 5px 8px;
        }
        .diagram-result-call.no {
            background: #fff7e6;
            color: #92400e;
        }
        .diagram-result-call.yes {
            background: #ecfdf5;
            color: #047857;
        }
        .diagram-result-call.wait {
            background: #eef6ff;
            color: #1d4ed8;
        }
        .model-diagram {
            min-height: 900px;
            position: relative;
        }
        .diagram-node {
            align-items: center;
            background:
                linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(248, 251, 253, 0.96));
            border: 2px solid #d4dde9;
            border-radius: 24px;
            box-shadow: 0 14px 30px rgba(15, 23, 42, 0.10);
            color: #0f172a;
            display: flex;
            flex-direction: column;
            justify-content: center;
            min-height: 102px;
            padding: 14px 16px;
            position: absolute;
            text-align: center;
            transform: translate(-50%, -50%);
            transition: border-color 220ms ease, box-shadow 220ms ease, opacity 220ms ease, transform 220ms ease, background 220ms ease;
            width: 222px;
            z-index: 3;
        }
        .diagram-node::before {
            background: #e2e8f0;
            border: 4px solid #ffffff;
            border-radius: 999px;
            box-shadow: 0 0 0 2px #cbd5e1;
            content: "";
            height: 16px;
            left: 16px;
            position: absolute;
            top: 16px;
            width: 16px;
        }
        .diagram-node.small {
            min-height: 92px;
            width: 188px;
        }
        .diagram-node.wide {
            min-height: 110px;
            width: 286px;
        }
        .diagram-node.score {
            min-height: 126px;
            width: 174px;
        }
        .diagram-node.pending {
            filter: grayscale(1);
            opacity: 0.48;
        }
        .diagram-node.done {
            opacity: 1;
        }
        .diagram-node.current {
            animation: diagram-pop 620ms cubic-bezier(.2,.8,.2,1) both, diagram-glow 1.8s ease-in-out infinite;
            border-color: #4aa1ff;
            box-shadow: 0 0 0 4px rgba(74, 161, 255, 0.15), 0 18px 40px rgba(15, 23, 42, 0.14);
            opacity: 1;
        }
        .diagram-panel.baseline .diagram-node.current {
            background: linear-gradient(180deg, #ffffff, #f1f5f9);
            border-color: #64748b;
            box-shadow: 0 0 0 6px rgba(100, 116, 139, 0.16), 0 24px 52px rgba(15, 23, 42, 0.18);
        }
        .diagram-panel.baseline .diagram-node.current::before,
        .diagram-panel.baseline .diagram-node.done::before {
            background: #64748b;
            box-shadow: 0 0 0 2px #94a3b8, 0 0 24px rgba(100, 116, 139, 0.38);
        }
        .diagram-panel.aware .diagram-node.current {
            background: linear-gradient(180deg, #ffffff, #ecfdf5);
            border-color: #12824c;
            box-shadow: 0 0 0 6px rgba(18, 130, 76, 0.18), 0 24px 52px rgba(15, 23, 42, 0.18);
        }
        .diagram-panel.aware .diagram-node.current::before,
        .diagram-panel.aware .diagram-node.done::before {
            background: #10b981;
            box-shadow: 0 0 0 2px #86efac, 0 0 24px rgba(16, 185, 129, 0.38);
        }
        .diagram-node-label {
            color: #6b7788;
            font-size: 0.64rem;
            font-weight: 950;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .diagram-node-title {
            color: #0f172a;
            font-size: 1.06rem;
            font-weight: 950;
            line-height: 1.1;
            margin-top: 5px;
        }
        .diagram-node-copy {
            color: #5f6f84;
            font-size: 0.76rem;
            font-weight: 850;
            line-height: 1.28;
            margin-top: 6px;
        }
        .diagram-score {
            color: #0f172a;
            font-size: 1.85rem;
            font-weight: 950;
            line-height: 1;
            margin-top: 8px;
        }
        .diagram-lift {
            background: #ecfdf5;
            border: 1px solid #bbf7d0;
            border-radius: 999px;
            color: #047857;
            font-size: 0.7rem;
            font-weight: 950;
            margin-top: 7px;
            padding: 4px 7px;
        }
        .diagram-svg {
            inset: 0;
            pointer-events: none;
            position: absolute;
            z-index: 1;
        }
        .diagram-link {
            fill: none;
            opacity: 0.28;
            stroke: #b4c0cf;
            stroke-linecap: round;
            stroke-width: 4;
            transition: opacity 220ms ease;
        }
        .diagram-link.active {
            animation: link-draw 900ms ease-out both, link-flow 1.8s ease-in-out infinite 900ms;
            opacity: 1;
            stroke-dasharray: 12 10;
        }
        .diagram-panel.baseline .diagram-link.active {
            stroke: #64748b;
        }
        .diagram-panel.aware .diagram-link.active {
            stroke: #12824c;
        }
        .diagram-link.new-score {
            stroke-width: 6;
        }
        @keyframes diagram-pop {
            0% { opacity: 0; transform: translate(-50%, -50%) scale(.86); }
            68% { opacity: 1; transform: translate(-50%, -50%) scale(1.05); }
            100% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
        }
        @keyframes diagram-glow {
            0%, 100% { filter: saturate(1); }
            50% { filter: saturate(1.2); }
        }
        @keyframes link-draw {
            0% { stroke-dashoffset: 140; }
            100% { stroke-dashoffset: 0; }
        }
        @keyframes link-flow {
            0% { stroke-dashoffset: 0; }
            100% { stroke-dashoffset: -40; }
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
        .moving-edge {
            align-items: center;
            display: grid;
            gap: 10px;
            grid-template-columns: 1fr auto 1fr;
            min-height: 28px;
            opacity: 0.24;
        }
        .moving-edge.active {
            opacity: 1;
        }
        .moving-edge::before,
        .moving-edge::after {
            background: linear-gradient(90deg, transparent, #94a3b8, transparent);
            content: "";
            height: 2px;
            overflow: hidden;
            position: relative;
        }
        .moving-edge-label {
            background: #0f172a;
            border-radius: 999px;
            color: #ffffff;
            font-size: 0.68rem;
            font-weight: 950;
            padding: 6px 9px;
            text-align: center;
            white-space: nowrap;
        }
        .aware .moving-edge-label {
            background: #047857;
        }
        .edge-pulse {
            background: linear-gradient(90deg, transparent, #55c7f7, transparent);
            border-radius: 999px;
            height: 3px;
            margin: 4px 0;
            width: 100%;
        }
        .moving-edge.active .edge-pulse {
            animation: path-pulse 1.8s ease-in-out infinite;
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
            .case-stage {
                padding: 16px;
            }
            .case-topbar,
            .case-stage-hero,
            .case-pair-ribbon,
            .diagram-split,
            .model-split,
            .tree-row,
            .tree-row.two,
            .model-map-header {
                grid-template-columns: 1fr;
            }
            .case-topbar-center,
            .case-topbar-title {
                min-width: 0;
                text-align: left;
            }
            .case-topbar-buttons {
                grid-template-columns: 1fr;
            }
            .diagram-panel {
                min-height: 980px;
            }
            .diagram-panel + .diagram-panel {
                border-left: 0;
                border-top: 1px solid #d8e1ec;
            }
            .diagram-node {
                width: 168px;
            }
            .diagram-node.wide {
                width: 210px;
            }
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
        '<div class="caught-card">'
        f'<div class="caught-title">{escape(str(row["primary_name"]))} vs {escape(str(row["variant_name"]))}</div>'
        f'<div class="caught-note">Baseline called match at {format_score(float(row["baseline_score"]))}; origin-aware caught it as no match using {escape(rule_label(str(row["rule"])))}.</div>'
        "</div>"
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
                    <div class="impact-kpi-label">Rows evaluated</div>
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


def render_case_study_tab() -> None:
    """Render the main customer-facing model-map walkthrough."""
    name_a = "Omar ibn al Khattab"
    name_b = "Umar b. Khattab"
    baseline = score_pair(name_a, name_b)
    smart = score_pair_convention_aware(name_a, name_b)
    base_score = format_score(baseline.score)
    smart_score = format_score(smart.score)
    threshold = format_score(baseline.threshold)
    lift = smart.score - baseline.score
    baseline_width = int(round(baseline.score * 100))
    smart_width = int(round(smart.score * 100))
    threshold_width = int(round(baseline.threshold * 100))
    walkthrough_steps = [
        ("Plain-text read", "Baseline normalizes both names and turns every word into ordinary text tokens."),
        ("Generic similarity", "Baseline scores spelling, sound, shared words, and word order without knowing name roles."),
        ("Baseline call", f"Baseline stops at {base_score}, below the {threshold} match cutoff."),
        ("Role detection", "Origin-aware matcher labels each token as given name, marker, particle, or family name."),
        ("Marker folding", "It folds ibn and b. as the same patronymic marker pattern, and treats al as a family-name particle."),
        ("Role alignment", "It compares like roles: given name to given name, family name to family name, marker to marker."),
        ("Final lift", f"That structure evidence raises the score from {base_score} to {smart_score} and changes the call to match."),
    ]
    step_key = "case_manual_step"
    st.session_state.setdefault(step_key, 0)
    current_step = int(st.session_state[step_key])

    def step_state(index: int) -> str:
        if current_step == index:
            return "current"
        if current_step > index:
            return "done"
        return "pending"

    def edge_state(index: int) -> str:
        return "moving-edge active" if current_step >= index else "moving-edge"
    live_note = walkthrough_steps[current_step][1]
    baseline_outcome_score = base_score if current_step >= 2 else "--"
    baseline_outcome_call = decision_label(baseline.decision) if current_step >= 2 else "waiting"
    baseline_outcome_class = "no" if current_step >= 2 else "wait"
    aware_outcome_score = smart_score if current_step >= 6 else base_score if current_step >= 3 else "--"
    aware_outcome_call = decision_label(smart.decision) if current_step >= 6 else "checking" if current_step >= 3 else "waiting"
    aware_outcome_class = "yes" if current_step >= 6 else "wait"
    baseline_final_score = base_score if current_step >= 2 else "--"
    aware_start_score = base_score if current_step >= 6 else "--"
    aware_final_score = smart_score if current_step >= 6 else "--"
    baseline_new_score_text = "keeps raw score" if current_step >= 2 else "waiting"
    aware_lift_text = f"+{lift:.2f} lift" if current_step >= 6 else "waiting"

    def diagram_node(
        index: int,
        label: str,
        title: str,
        copy: str,
        left: int,
        top: int,
        extra_class: str = "",
        extra_html: str = "",
    ) -> str:
        class_name = f"diagram-node {extra_class} {step_state(index)}".strip()
        return (
            f'<div class="{class_name}" style="left: {left}%; top: {top}%;">'
            f'<div class="diagram-node-label">{escape(label)}</div>'
            f'<div class="diagram-node-title">{escape(title)}</div>'
            f'<div class="diagram-node-copy">{escape(copy)}</div>'
            f"{extra_html}"
            "</div>"
        )

    def diagram_link(index: int, path: str, extra_class: str = "") -> str:
        active_class = "active" if current_step >= index else ""
        class_name = f"diagram-link {extra_class} {active_class}".strip()
        return f'<path class="{class_name}" d="{path}" />'

    case_html = dedent(
        f"""
        <div class="case-stage">
            <div class="case-step-status">
                <strong>Step {current_step + 1} of {len(walkthrough_steps)}</strong>
                {escape(walkthrough_steps[current_step][0])}
            </div>
            <div class="case-live-note">Now showing: {escape(live_note)}</div>

            <div class="diagram-split">
                <section class="diagram-panel baseline">
                    <div class="diagram-title-row">
                        <div>
                            <div class="model-tab-label">Tab 1 · baseline</div>
                            <div class="diagram-title">Baseline</div>
                            <div class="diagram-subtitle">Name 1 and Name 2 become plain tokens, then one similarity score decides the match.</div>
                        </div>
                        <div class="diagram-result">
                            <div class="diagram-result-score">{baseline_outcome_score}</div>
                            <div class="diagram-result-call {baseline_outcome_class}">{escape(baseline_outcome_call)}</div>
                        </div>
                    </div>
                    <div class="model-diagram">
                        <svg class="diagram-svg" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
                            {diagram_link(0, "M22 10 C22 17 22 21 22 26")}
                            {diagram_link(0, "M78 10 C78 17 78 21 78 26")}
                            {diagram_link(1, "M22 38 C24 50 39 52 50 56")}
                            {diagram_link(1, "M78 38 C76 50 61 52 50 56")}
                            {diagram_link(2, "M50 63 C50 72 37 74 32 78")}
                            {diagram_link(2, "M32 84 C43 89 58 89 70 84", "new-score")}
                        </svg>
                        {diagram_node(0, "Name 1", name_a, "Normalize letters only", 22, 10, "small")}
                        {diagram_node(0, "Name 2", name_b, "No marker or role detection", 78, 10, "small")}
                        {diagram_node(0, "Tokens", "Plain text tokens", "keeps ibn + al as ordinary words", 22, 31, "small")}
                        {diagram_node(0, "Tokens", "Plain text tokens", "keeps b. as ordinary text", 78, 31, "small")}
                        {diagram_node(1, "Compare", "Generic similarity", "spelling, sound, overlap, word order", 50, 58, "wide")}
                        {diagram_node(2, "Score", "Raw score", f"{base_score} is below cutoff {threshold}", 32, 82, "score", f'<div class="diagram-score">{baseline_final_score}</div>')}
                        {diagram_node(2, "Call", "Baseline decision", baseline_new_score_text, 70, 82, "score", f'<div class="diagram-score">{baseline_final_score}</div>')}
                    </div>
                </section>

                <section class="diagram-panel aware">
                    <div class="diagram-title-row">
                        <div>
                            <div class="model-tab-label">Tab 2 · origin-aware</div>
                            <div class="diagram-title">Origin-aware matcher</div>
                            <div class="diagram-subtitle">Name 1 and Name 2 become roles first, then marker folding and alignment improve the score.</div>
                        </div>
                        <div class="diagram-result">
                            <div class="diagram-result-score">{aware_outcome_score}</div>
                            <div class="diagram-result-call {aware_outcome_class}">{escape(aware_outcome_call)}</div>
                        </div>
                    </div>
                    <div class="model-diagram">
                        <svg class="diagram-svg" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
                            {diagram_link(3, "M22 10 C22 17 22 21 22 26")}
                            {diagram_link(3, "M78 10 C78 17 78 21 78 26")}
                            {diagram_link(4, "M22 38 C24 48 41 49 50 51")}
                            {diagram_link(4, "M78 38 C76 48 59 49 50 51")}
                            {diagram_link(5, "M50 58 C50 63 50 66 50 70")}
                            {diagram_link(6, "M50 76 C49 82 40 83 34 87")}
                            {diagram_link(6, "M34 91 C45 96 59 95 72 89", "new-score")}
                        </svg>
                        {diagram_node(3, "Name 1", name_a, "Detect given / marker / family roles", 22, 10, "small")}
                        {diagram_node(3, "Name 2", name_b, "Detect abbreviation and family role", 78, 10, "small")}
                        {diagram_node(3, "Roles", "Name 1 roles", "Omar=given, ibn=marker, al=particle, Khattab=family", 22, 31, "small")}
                        {diagram_node(3, "Roles", "Name 2 roles", "Umar=given, b.=marker, Khattab=family", 78, 31, "small")}
                        {diagram_node(4, "Rule", "Fold patronymic marker", "ibn and b. mean the same name-structure pattern", 50, 54, "wide")}
                        {diagram_node(5, "Compare", "Role alignment", "given-to-given, marker-to-marker, family-to-family", 50, 72, "wide")}
                        {diagram_node(6, "Start", "Baseline score", "same starting score before name rules", 34, 91, "score", f'<div class="diagram-score">{aware_start_score}</div>')}
                        {diagram_node(6, "Lift", "Adjusted score", "structure evidence raises the score", 72, 91, "score", f'<div class="diagram-score">{aware_final_score}</div><div class="diagram-lift">{aware_lift_text}</div>')}
                    </div>
                </section>
            </div>
        </div>
        """,
    ).strip().replace("\n\n", "\n")
    top_cols = st.columns([4, 2.2, 4], gap="small")
    with top_cols[0]:
        st.markdown(
            f"""
            <div class="case-pair-card">
                <div class="case-pair-label">Name 1</div>
                <div class="case-pair-value">{escape(name_a)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with top_cols[1]:
        st.markdown('<div class="case-topbar-title">How the match decision moves</div>', unsafe_allow_html=True)
        button_cols = st.columns(3, gap="small")
        with button_cols[0]:
            if st.button("Previous", key="case_previous_step", width="stretch", disabled=current_step == 0):
                st.session_state[step_key] = max(0, current_step - 1)
                st.rerun()
        with button_cols[1]:
            if st.button("Next step", key="case_next_step", width="stretch", disabled=current_step == len(walkthrough_steps) - 1):
                st.session_state[step_key] = min(len(walkthrough_steps) - 1, current_step + 1)
                st.rerun()
        with button_cols[2]:
            if st.button("Reset", key="case_reset_step", width="stretch"):
                st.session_state[step_key] = 0
                st.rerun()
    with top_cols[2]:
        st.markdown(
            f"""
            <div class="case-pair-card">
                <div class="case-pair-label">Name 2</div>
                <div class="case-pair-value">{escape(name_b)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown('<div class="case-topbar-spacer">&nbsp;</div>', unsafe_allow_html=True)
    st.markdown(case_html, unsafe_allow_html=True)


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


def render_convention_guide() -> None:
    origin_cards = [
        (
            "Initials",
            "R. Madhavan vs Ranganathan Madhavan",
            "Treats a single-letter token as possible evidence for a fuller given name instead of penalizing the missing letters.",
        ),
        (
            "Surname particles",
            "Anna van der Berg vs Anna Vanderberg",
            "Handles particles like van, der, de, al, and von as surname structure, so spacing differences do not dominate the score.",
        ),
        (
            "Family-name order",
            "Xi Jinping vs Jinping Xi",
            "Checks whether the same name parts appear in family-name-first order before treating the reversed tokens as a mismatch.",
        ),
        (
            "Patronymic markers",
            "Mohammed bin Salman vs Mohamed b. Salman",
            "Recognizes markers like bin, ibn, bint, and bt as structural words around the name rather than unrelated extra tokens.",
        ),
        (
            "Transliteration",
            "Michael Jackson vs Майкл Джексон",
            "Detects script differences and compares romanized variants before deciding the names are unrelated.",
        ),
        (
            "Shared-surname guard",
            "John Smith vs Jane Smith",
            "Reduces false positives when the only strong overlap is a shared surname but the given names point to different records.",
        ),
        (
            "Spanish compound surnames",
            "Gabriel García Márquez vs Gabriel García",
            "Treats paternal and maternal surnames as separable tokens, so a dropped maternal surname does not read as a mismatch.",
        ),
        (
            "Hyphenated and multi-word surnames",
            "Maria Lopez-Garcia vs Maria Lopez Garcia",
            "Normalizes hyphen and spacing variants of a compound surname before comparing tokens.",
        ),
        (
            "Mononyms",
            "Sukarno vs Sukarno",
            "Recognizes single-token names instead of assuming a missing given or family name.",
        ),
        (
            "Chinese romanization variants",
            "Zhang Wei vs Chang Wei",
            "Accounts for differing romanization systems (Pinyin vs Wade-Giles) for the same underlying name.",
        ),
        (
            "Slavic patronymics",
            "Ivan Petrovich Sokolov vs Ivan Sokolov",
            "Treats a patronymic as an optional middle element rather than a missing or mismatched surname.",
        ),
        (
            "Nicknames and diminutives",
            "Robert Smith vs Bob Smith",
            "Matches informal given-name variants against formal records using a nickname mapping rather than string similarity alone.",
        ),
    ]
    cards_html = []
    for title, example, action in origin_cards:
        cards_html.append(
            '<div class="convention-card">'
            f'<div class="convention-title">{escape(title)}</div>'
            f'<div class="convention-example">{escape(example)}</div>'
            f'<div class="convention-action">{escape(action)}</div>'
            "</div>"
        )

    st.markdown(
        f"""
        <div class="section-label">How Name Origins Change The Score</div>
        <div class="section-subtitle">
            The system does not label a person's background. It detects structural patterns in the two name strings and changes the comparison rule only when that pattern matters.
        </div>
        <div class="convention-band">
            <div class="comparison-panel">
                <div class="comparison-row">
                    <div class="comparison-name">Origin-blind baseline</div>
                    <div class="comparison-copy">
                        Compares every pair mostly the same way: spelling, shared words, word order, and pronunciation-like similarity.
                    </div>
                </div>
                <div class="comparison-row">
                    <div class="comparison-name">Origin-aware matcher</div>
                    <div class="comparison-copy">
                        First detects the name pattern, then chooses the matching rule that fits the pattern. That can raise a true variant or lower a misleading same-surname match.
                    </div>
                </div>
                <div class="comparison-row">
                    <div class="comparison-name">Gray-zone reviewer</div>
                    <div class="comparison-copy">
                        If the score is uncertain, the tiebreaker reviews the detected structure and explains why the final decision should be match or no match.
                    </div>
                </div>
            </div>
            <div class="convention-grid">
                {''.join(cards_html)}
            </div>
        </div>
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


def render_name_pair_workspace() -> tuple[str, str, str | None]:
    st.markdown(
        '<div class="section-label">Name Pair Workspace</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="section-subtitle">Use a prepared scenario or switch to custom testing and type any two names.</div>',
        unsafe_allow_html=True,
    )
    with st.container(border=True, key="name_pair_workspace"):
        input_mode = st.radio(
            "Input mode",
            ["Example scenario", "Custom name test"],
            horizontal=True,
        )

        if input_mode == "Example scenario":
            selected = st.selectbox("Scenario", list(EXAMPLES.keys()))
            default_a, default_b, example_note = EXAMPLES[selected]

            col_a, col_b = st.columns(2)
            with col_a:
                name_a = st.text_input("First name record", value=default_a, key=f"example_a_{selected}")
            with col_b:
                name_b = st.text_input("Second name record", value=default_b, key=f"example_b_{selected}")

            st.caption(example_note)
        else:
            selected = None
            st.caption("Type any two name records below. The results update automatically.")
            col_a, col_b = st.columns(2)
            with col_a:
                name_a = st.text_input("Custom name A", placeholder="Example: Anna van der Berg")
            with col_b:
                name_b = st.text_input("Custom name B", placeholder="Example: Anna Vanderberg")

            if not name_a.strip() or not name_b.strip():
                st.info("Enter both names to run the comparison.")
                st.stop()

    return name_a, name_b, selected


def render_decision_review(baseline, smart, tiebreaker) -> None:
    changed = baseline.decision != smart.decision
    score_delta = smart.score - baseline.score

    st.markdown('<div class="section-label">Decision Review</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">The baseline shows what a general string matcher would do. The origin-aware matcher shows how name structure changes the result.</div>',
        unsafe_allow_html=True,
    )

    if changed:
        summary = (
            f"The origin-aware matcher changed the call from {decision_label(baseline.decision).lower()} "
            f"to {decision_label(smart.decision).lower()}."
        )
    elif abs(score_delta) >= 0.01:
        summary = f"The decision stayed the same, but the origin-aware score moved by {score_delta:+.2f}."
    else:
        summary = "Both methods agree on this pair."
    st.markdown(
        f"""
        <div class="winner">
            Recommendation: {escape(decision_label(tiebreaker.decision))} · {escape(summary)}
        </div>
        """,
        unsafe_allow_html=True,
    )
    render_score_story(baseline, smart)
    render_model_narrative(baseline, smart)

    result_col_a, result_col_b = st.columns(2)
    with result_col_a:
        render_decision_card(
            "Origin-blind baseline",
            baseline.decision,
            baseline.score,
            "Compares normalized strings, token overlap, spelling similarity, and phonetic similarity.",
            f"Threshold {baseline.threshold:.2f}",
            "warn" if changed else None,
        )
        render_method_steps(baseline_steps(baseline))
    with result_col_b:
        render_decision_card(
            "Origin-aware matcher",
            smart.decision,
            smart.score,
            smart.explanation,
            rule_label(smart.rule),
        )
        render_method_steps(convention_aware_steps(smart))


def render_gray_zone_review(tiebreaker) -> None:
    st.markdown('<div class="section-label">Gray-Zone Escalation</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">Customer-facing audit view of whether the pair needed a tiebreaker and what evidence was reviewed.</div>',
        unsafe_allow_html=True,
    )
    render_tiebreaker_panel(tiebreaker)


def render_detected_structure(name_a: str, name_b: str, compact: bool = False) -> None:
    st.markdown('<div class="section-label">Detected Name Structure</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">These are structural signals in the strings, not demographic labels.</div>',
        unsafe_allow_html=True,
    )
    if compact:
        render_detection(name_a, "First record")
        st.markdown('<div style="height: 10px;"></div>', unsafe_allow_html=True)
        render_detection(name_b, "Second record")
        return

    det_col_a, det_col_b = st.columns(2)
    with det_col_a:
        render_detection(name_a, "First record")
    with det_col_b:
        render_detection(name_b, "Second record")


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


def render_live_matcher_tab() -> None:
    name_a, name_b, selected_scenario = render_name_pair_workspace()
    baseline = score_pair(name_a, name_b)
    smart = score_pair_convention_aware(name_a, name_b)
    tiebreaker = cached_review_pair(name_a, name_b)

    if selected_scenario == CULTURAL_AWARENESS_SCENARIO:
        render_cultural_awareness_examples()
        return

    result_col, audit_col = st.columns([0.66, 0.34], gap="large")
    with result_col:
        render_decision_review(baseline, smart, tiebreaker)
    with audit_col:
        render_detected_structure(name_a, name_b, compact=True)

    render_gray_zone_review(tiebreaker)


def render_evaluation_tab(
    baseline_rows: list[dict[str, object]],
    smart_rows: list[dict[str, object]],
) -> None:
    st.markdown('<div class="section-label">Dataset-Level Results</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-subtitle">Side-by-side evaluation across the current synthetic, Wikidata, and cross-script datasets.</div>',
        unsafe_allow_html=True,
    )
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
        render_evaluation_tab(baseline_rows, smart_rows)


if __name__ == "__main__":
    main()
