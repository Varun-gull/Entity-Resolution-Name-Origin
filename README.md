# Entity-Resolution-Name-Origin

This project explores naming convention structures that affect entity resolution, including token order, particles, patronymics, multi surname patterns, transliteration, and script detection.

## Goal

Create a convention-aware name matching pipeline that can compare an origin-blind baseline against name-structure-aware matching rules. The project describes naming conventions, not people: it does not infer race, ethnicity, nationality, identity, or birthplace.

## Current Phase

Week 3: rules-first convention detector.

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
- Added a baseline report in `docs/week2_baseline_report.md`.

## Week 3 Progress

- Added a rules-first convention detector in `src/name_origin/convention_detector.py`.
- Detects structural signals such as initials, particles, patronymic markers, hyphenated tokens, mononyms, comma-order names, family-name-first candidates, and script/transliteration needs.
- Added tests for detector signals and guardrails against nationality/culture claims.
- Added a Week 3 detector report in `docs/week3_convention_detector.md`.

## Run The Trial Utility

```bash
python3 -m src.name_origin.script_detection
python3 -m unittest tests/test_script_detection.py
```

## Run The Week 2 Baseline

```bash
python3 -m src.name_origin.baseline_matcher "Mohammed bin Salman" "Mohamed b. Salman"
python3 -m src.name_origin.build_week2_pairs
python3 -m src.name_origin.build_wikidata_pairs
python3 -m src.name_origin.evaluate_baseline
python3 -m src.name_origin.evaluate_baseline data/wikidata_name_pairs.csv
python3 -m unittest discover tests
```

## Run The Week 3 Detector

```bash
python3 -m src.name_origin.convention_detector
python3 -m src.name_origin.convention_detector "Anna van der Berg" "Mohammed bin Salman" "R. Madhavan" "习近平"
python3 -m unittest discover tests
```
