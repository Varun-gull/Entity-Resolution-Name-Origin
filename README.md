# Entity-Resolution-Name-Origin

This project explores naming convention structures that affect entity resolution, including token order, particles, patronymics, multi surname patterns, transliteration, and script detection.

## Goal

Create a convention-aware name matching pipeline that can compare an origin-blind baseline against name-structure-aware matching rules. The project describes naming conventions, not people: it does not infer race, ethnicity, nationality, identity, or birthplace.

## Current Phase

Week 1: kickoff and exploration.

## Week 1 Progress

- Created the project repository and Python environment outline.
- Drafted a taxonomy of 12 naming-convention families in `docs/naming_convention_taxonomy.md`.
- Surveyed starting references and libraries in `docs/week1_library_survey.md`.
- Added a small Unicode script detector for non-Latin names in `src/name_origin/script_detection.py`.
- Added unit tests for Latin, Arabic, Han, Cyrillic, and mixed-script names.

## Run The Trial Utility

```bash
python3 -m src.name_origin.script_detection
python3 -m unittest tests/test_script_detection.py
```
