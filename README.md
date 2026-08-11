# Name Origin Intelligence

Name Origin Intelligence is an explainable entity-resolution prototype for personal-name matching. It compares a standard origin-blind baseline against a convention-aware matcher that detects name-structure patterns before making a match decision.

The project is complete and was delivered with a live Streamlit demo, evaluation reports, public-data-backed priors, and automated tests.

## What It Does

Traditional name matchers often treat every token the same way. This project adds a name-structure layer that asks which parts of a name should matter most before applying the final score.

The matcher handles patterns such as:

- Initials and initial expansion
- Surname particles such as `al`, `de`, `van`, and `der`
- Patronymic markers such as `bin`, `ibn`, `bint`, and abbreviated forms
- Family-name-first ordering
- Nickname and diminutive variants
- Romanization and transliteration variants
- Compound and multi-token surnames
- Mononyms and cross-script name pairs
- False-positive guards for misleading shared given names or surnames

The system analyzes name strings and naming structures only. It does not infer race, ethnicity, nationality, identity, birthplace, religion, or personal background.

## Final Results

### Scaled Synthetic Benchmark

The main benchmark contains 12,000 name pairs across 12 naming-convention families.

| Metric | Baseline | Convention-Aware |
| --- | ---: | ---: |
| Precision | 0.52 | 0.70 |
| Recall | 0.80 | 0.94 |
| F1 | 0.63 | 0.81 |
| Accuracy | 0.51 | 0.77 |

F1 improved by `+0.18`, and accuracy improved by `+0.26`.

### Independent Holdout Dataset

The holdout set contains 1,200 separate name pairs that were not part of the main benchmark.

| Metric | Baseline | Convention-Aware |
| --- | ---: | ---: |
| Precision | 0.61 | 0.76 |
| Recall | 0.86 | 0.92 |
| F1 | 0.72 | 0.83 |
| Accuracy | 0.66 | 0.81 |

F1 improved by `+0.11`, and accuracy improved by `+0.15`.

### Human-Checkable Public/Real-Style Slice

The smaller Wikidata/cross-script slice is used as a human-checkable supplement to the synthetic benchmark.

| Metric | Baseline | Convention-Aware |
| --- | ---: | ---: |
| Precision | 1.00 | 1.00 |
| Recall | 0.63 | 0.91 |
| F1 | 0.77 | 0.95 |
| Accuracy | 0.69 | 0.92 |

F1 improved by `+0.18`.

## Architecture

The pipeline has five main steps:

1. Normalize the input names.
2. Score the pair with an origin-blind baseline.
3. Detect visible name-structure signals.
4. Apply convention-aware rules that raise, lower, or preserve the score.
5. Return the final decision with a plain-English explanation.

The baseline uses standard text and phonetic similarity signals. The convention-aware layer then adapts token sensitivity based on the role of each token. Structural or common tokens receive less standalone weight, while more distinctive or conventionally equivalent tokens receive more weight.

## Demo

The Streamlit demo is the main presentation surface for the project. It includes:

- Overview dashboard with headline lift metrics
- Interactive "How It Works" walkthrough
- Matcher page with prepared examples and custom name-pair testing
- Origins page explaining supported name-structure patterns
- Evaluation page with dataset-level results
- Gray-zone review details for ambiguous cases

Run the demo locally:

```bash
python3 -m streamlit run app.py --server.port 8701 --server.address localhost
```

Then open:

```text
http://localhost:8701
```

The app can also run on Streamlit's default port:

```bash
streamlit run app.py
```

## Key Files

- `app.py` - Streamlit demo frontend
- `src/name_origin/baseline_matcher.py` - origin-blind baseline matcher
- `src/name_origin/convention_detector.py` - structure detector
- `src/name_origin/convention_aware_matcher.py` - convention-aware scoring rules
- `src/name_origin/llm_tiebreaker.py` - optional local gray-zone review
- `data/week6_name_pairs.csv` - 12,000-pair scaled benchmark
- `data/holdout_name_pairs.csv` - 1,200-pair independent holdout set
- `data/wikidata_name_pairs.csv` - supplemental public/real-style alias pairs
- `data/cross_script_name_pairs.csv` - cross-script evaluation pairs
- `data/public_nicknames.csv` - public nickname/diminutive subset
- `data/public_name_frequencies.csv` - public name-frequency priors
- `docs/week6_evaluation_report.md` - main benchmark report
- `docs/holdout_evaluation_report.md` - holdout report
- `docs/week7_llm_tiebreaker_report.md` - gray-zone review report

## Run Evaluations

Run the complete test suite:

```bash
python3 -m unittest discover tests
```

Run the main benchmark:

```bash
python3 -m src.name_origin.evaluate_week6
```

Run the holdout evaluation:

```bash
python3 -m src.name_origin.evaluate_holdout
```

Run the convention-aware matcher on a single pair:

```bash
python3 -m src.name_origin.convention_aware_matcher "Omar ibn al Khattab" "Umar b. Khattab"
```

Run cross-script evaluation:

```bash
python3 -m src.name_origin.evaluate_convention_aware data/cross_script_name_pairs.csv
```

## Optional Local LLM Review

Gray-zone cases can be reviewed by a local Ollama model when available. The pipeline also includes a deterministic fallback, so tests and reports still work without Ollama.

```bash
python3 -m src.name_origin.llm_tiebreaker "Rebecca Hall" "Rachel Hall"
python3 -m src.name_origin.evaluate_week7
```

The default local model name is `qwen2.5-coder:7b`, unless `OLLAMA_TIEBREAKER_MODEL` is set.

## Project Summary

Name Origin Intelligence demonstrates that name matching improves when the system understands structure instead of treating every token as equal. The convention-aware matcher improved F1 and accuracy across the main benchmark, holdout data, and public/real-style evaluation slices while keeping every decision explainable.
