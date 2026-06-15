# Week 4 Convention-Aware Rules

## Objective

Week 4 combines the origin-blind baseline with the Week 3 structure detector. The goal is to make better match decisions using name-structure signals, not nationality, race, ethnicity, culture, birthplace, identity, or citizenship.

## Implementation

Files:

- `src/name_origin/convention_aware_matcher.py`
- `src/name_origin/evaluate_convention_aware.py`

The convention-aware matcher:

1. runs the Week 2 baseline matcher
2. runs the Week 3 convention detector on both names
3. applies targeted structural rules
4. returns a score, decision, rule name, and explanation

## Rules

Current rules:

- `initial_expansion`: raises score when initials align with expanded tokens
- `nickname_normalization`: raises score for a small controlled nickname map
- `family_name_order`: raises score when tokens match after family/given reversal
- `particle_folding`: raises score after folding particles such as `van`, `de`, or `al`
- `patronymic_marker_folding`: raises score after folding markers such as `bin`, `ibn`, or `bint`
- `compound_surname_overlap`: raises score when given name and compound surname tokens overlap
- `token_role_guard`: lowers obvious false positives with shared surname/different given name or shared given name/different surname

The token-role guard is disabled for non-Latin/cross-script cases where transliteration is needed, because Latin token logic is not reliable there.

## Results

Command:

```bash
python3 -m src.name_origin.evaluate_convention_aware
```

Synthetic benchmark:

```text
baseline: precision=0.51 recall=0.79 f1=0.62 accuracy=0.50
smart:    precision=0.63 recall=0.85 f1=0.73 accuracy=0.67
f1 lift:  +0.11
```

Largest improvements:

```text
nicknames_diminutives: baseline_f1=0.43 smart_f1=0.96 lift=+0.52
south_indian_initials: baseline_f1=0.35 smart_f1=0.86 lift=+0.51
western_given_surname: baseline_f1=0.48 smart_f1=0.95 lift=+0.47
east_asian_family_first: baseline_f1=0.69 smart_f1=0.82 lift=+0.13
```

Supplemental Wikidata sample:

```bash
python3 -m src.name_origin.evaluate_convention_aware data/wikidata_name_pairs.csv
```

```text
baseline: precision=1.00 recall=0.52 f1=0.68 accuracy=0.56
smart:    precision=1.00 recall=0.52 f1=0.68 accuracy=0.56
f1 lift:  +0.00
```

The smart rules do not yet improve cross-script Wikidata labels, because true transliteration tables/models are not implemented. That is a useful next target.

## Example

```bash
python3 -m src.name_origin.convention_aware_matcher "R. Madhavan" "Ranganathan Madhavan"
```

```text
Match: 0.91 (initial_expansion)
baseline: Match 0.89
explanation: Raised score because initials align with expanded tokens.
```

```bash
python3 -m src.name_origin.convention_aware_matcher "John Smith" "Jane Smith"
```

```text
No match: 0.40 (token_role_guard)
baseline: Match 1.00
explanation: Lowered score because the pair has shared surname but different given-name signal.
```

## Next Step

The next improvement should focus on cross-script and romanization handling. The Wikidata sample shows that names like Latin-vs-Chinese, Latin-vs-Arabic, and Latin-vs-Cyrillic often remain false negatives without a transliteration-aware layer.
