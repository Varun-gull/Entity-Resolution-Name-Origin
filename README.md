# Entity-Resolution-Name-Origin

This project explores naming convention structures that affect entity resolution, including token order, particles, patronymics, multi surname patterns, transliteration, and script detection.

## Goal

Create a convention-aware name matching pipeline that can compare an origin-blind baseline against name-structure-aware matching rules. The project describes naming conventions, not people: it does not infer race, ethnicity, nationality, identity, or birthplace.

## Current Phase

Week 7+: interactive demo polish, scaled evaluation, holdout testing, and gray-zone local LLM review.

## Week 1 Progress

- Created the project repository and Python environment outline.
- Drafted a taxonomy of 12 naming-convention families in `docs/naming_convention_taxonomy.md`.
- Surveyed starting references and libraries in `docs/week1_library_survey.md`.
- Added a small Unicode script detector for non-Latin names in `src/name_origin/script_detection.py`.
- Added unit tests for Latin, Arabic, Han, Cyrillic, and mixed-script names.

## Week 2 Progress

- Added an origin-blind baseline matcher using RapidFuzz, Jellyfish, and Unidecode.
- Added a deterministic synthetic test-data builder.
- Committed a 240-row convention-grouped test set in `data/week2_name_pairs.csv`.
- Added a supplemental 32-row Wikidata label/alias sample in `data/wikidata_name_pairs.csv`.
- Added baseline evaluation by convention family.
- Added a combined baseline report in `docs/week2_baseline_report.md`.

## Week 3 Progress

- Added a rules-first convention detector in `src/name_origin/convention_detector.py`.
- Detects structural signals such as initials, particles, patronymic markers, hyphenated tokens, mononyms, comma-order names, family-name-first candidates, and script/transliteration needs.
- Added a labeled detector validation set and per-family accuracy report.
- Added tests for detector signals, detector evaluation, and guardrails against nationality/culture claims.

## Week 4 Progress

- Added a convention-aware matcher in `src/name_origin/convention_aware_matcher.py`.
- Added a baseline-vs-smart comparison evaluator in `src/name_origin/evaluate_convention_aware.py`.
- Added rules for initials, nicknames, family-name order, particles, patronymic markers, compound surnames, and token-role false-positive guards.
- Improved the early synthetic benchmark F1 from `0.62` to `0.73`.
- Added a conservative transliteration alias layer for cross-script Wikidata labels.
- Improved supplemental Wikidata F1 from `0.68` to `0.93`.
- Added a broader 20-row cross-script evaluation set in `data/cross_script_name_pairs.csv`.
- Added generic Cyrillic romanization and reusable normalization variants for cross-script matching.

## Week 5 Progress

- Added an end-to-end Streamlit demo in `app.py`.
- Added preset examples plus a custom name testing mode for trying arbitrary name pairs.
- Wired the page through the full flow: two names in, structure detection, baseline score, convention-aware score, final decision, and plain-English explanation.
- Added example-specific explanations for initials, surname particles, family-name order, nicknames, transliteration, and false-positive surname/given-name overlap.
- Polished the demo into a light, modern interface called Name Origin Intelligence.
- Added the current navigation views: Overview, How It Works, Matcher, Origins, and Evaluation.
- Added an interactive How It Works model map that steps both the baseline and origin-aware matcher through the same name pair.
- Added matcher scenario chips, custom pair testing, structure chips, score movement rail, gray-zone review details, and cultural-awareness example cards.

## Week 6 Progress

- Added `data/week6_name_pairs.csv`, a 12,000-row scaled synthetic evaluation set with 1,000 rows per convention family.
- Added `src/name_origin/build_week6_pairs.py` to regenerate the scaled benchmark deterministically.
- Added `src/name_origin/evaluate_week6.py` to report overall lift, per-family lift, error-rate range, and error-rate standard deviation.
- Added `docs/week6_evaluation_report.md` with separate sections for the scaled synthetic benchmark and human-checkable Wikidata/cross-script slice.
- Updated the Streamlit app to show the Week 6 scaled synthetic benchmark in the dataset-level results.
- Current scaled synthetic result: baseline F1 `0.63` to convention-aware F1 `0.81`, with accuracy moving from `0.51` to `0.77`.
- Current human-checkable Wikidata/cross-script slice result: baseline F1 `0.77` to convention-aware F1 `0.95`.

## Week 7 Progress

- Added `src/name_origin/llm_tiebreaker.py`, a gray-zone tiebreaker that can use a local Ollama model for ambiguous pairs.
- Kept a deterministic fallback so the app, reports, and tests still run even when Ollama is not available.
- Defined the initial gray-zone band as scores from `0.74` to `0.88`.
- Added escalation logging to JSONL with pair, scores, rule, explanation, latency, and estimated cost fields.
- Added `src/name_origin/evaluate_week7.py` to generate a Week 7 tiebreaker report.
- Added `docs/week7_llm_tiebreaker_report.md` with sample explanations for escalated decisions.
- Added tests for gray-zone detection, local-LLM routing, fallback behavior, escalation logging, and report generation.

## Holdout Evaluation Dataset

- Added `data/holdout_name_pairs.csv`, a separate 1,200-row holdout dataset with the same schema as the main name-pair evaluation files.
- Balanced the holdout set across 12 convention families with 100 rows per family and a 600/600 match-vs-non-match split.
- Added `src/name_origin/build_holdout_pairs.py` to regenerate the independent holdout set deterministically.
- Added `src/name_origin/evaluate_holdout.py` to evaluate the current baseline and convention-aware matcher on this independent test set.
- Added `docs/holdout_evaluation_report.md`, including overall metrics, per-family lift, and current misses to investigate for future rule improvements.

## Public Data Source Plan

- Added `docs/public_data_source_plan.md` to map public sources to the name-convention signals they can support.
- Planned public-source expansion around Wikidata labels/aliases, Unicode CLDR person-name rules, public surname frequency priors, public given-name frequency priors, and W3C naming references.
- Added `data/public_nicknames.csv`, a focused Apache-2.0 nickname/diminutive subset from `carltonnorthern/nicknames`, loaded by `src/name_origin/nickname_aliases.py`.
- Added `data/public_name_frequencies.csv`, a focused public frequency-prior seed for common surname and given-name tokens, loaded by `src/name_origin/name_frequency_priors.py`.
- Kept the data policy explicit: public data should support name-structure matching, not demographic or identity inference.

## Current Demo Features

- Overview dashboard with headline lift metrics and dataset impact.
- How It Works walkthrough showing the same Middle Eastern name pair through two lanes: origin-blind baseline and origin-aware matcher.
- Matcher page with prepared scenarios, a custom two-name test box, detected structure chips, baseline vs origin-aware score movement, and gray-zone tiebreaker explanation.
- Origins page with clickable convention examples for initials, particles, family-name order, patronymics, transliteration, compound surnames, mononyms, romanization variants, Slavic patronymics, nicknames, and false-positive guards.
- Evaluation page with dataset-level metric cards and raw metric tables.

## Run The Trial Utility

```bash
python3 -m src.name_origin.script_detection
python3 -m unittest tests/test_script_detection.py
```

## Run The Week 2 Pipeline

```bash
python3 -m src.name_origin.baseline_matcher "Mohammed bin Salman" "Mohamed b. Salman"
python3 -m src.name_origin.build_week2_pairs
python3 -m src.name_origin.build_wikidata_pairs
python3 -m src.name_origin.evaluate_baseline
python3 -m src.name_origin.evaluate_baseline data/wikidata_name_pairs.csv
python3 -m src.name_origin.convention_detector
python3 -m src.name_origin.convention_detector "Anna van der Berg" "Mohammed bin Salman" "R. Madhavan" "习近平"
python3 -m src.name_origin.evaluate_convention_detector
python3 -m src.name_origin.convention_aware_matcher "R. Madhavan" "Ranganathan Madhavan"
python3 -m src.name_origin.convention_aware_matcher "John Smith" "Jane Smith"
python3 -m src.name_origin.convention_aware_matcher "Michael Jackson" "Майкл Джексон"
python3 -m src.name_origin.evaluate_convention_aware
python3 -m src.name_origin.evaluate_convention_aware data/wikidata_name_pairs.csv
python3 -m src.name_origin.evaluate_convention_aware data/cross_script_name_pairs.csv
python3 -m unittest discover tests
```

## Run The Week 6 Evaluation

```bash
python3 -m src.name_origin.build_week6_pairs
python3 -m src.name_origin.evaluate_week6
python3 -m unittest tests/test_week6_evaluation.py
```

## Run The Holdout Evaluation

```bash
python3 -m src.name_origin.build_holdout_pairs
python3 -m src.name_origin.evaluate_holdout
python3 -m src.name_origin.evaluate_convention_aware data/holdout_name_pairs.csv
python3 -m unittest tests/test_holdout_dataset.py
```

## Run The Week 7 Tiebreaker

```bash
# Optional for live local LLM review:
# ollama pull qwen2.5-coder:7b
python3 -m src.name_origin.llm_tiebreaker "Rebecca Hall" "Rachel Hall"
python3 -m src.name_origin.evaluate_week7
python3 -m unittest tests/test_llm_tiebreaker.py
```

The live tiebreaker uses `OLLAMA_TIEBREAKER_MODEL` when set, otherwise `qwen2.5-coder:7b`.
If Ollama is offline or returns an invalid response, the code automatically falls back to the deterministic local review.

## Run The Demo App

```bash
streamlit run app.py
```

Open the local URL Streamlit prints, usually `http://localhost:8501`.
For the current local demo sessions in this project, we have also been using port `8701`:

```bash
python3 -m streamlit run app.py --server.port 8701 --server.headless true
```
