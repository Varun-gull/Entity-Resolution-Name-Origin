# Week 2 Baseline Report

## Objective

Week 2 establishes the origin-blind baseline that the later convention-aware matcher must beat. The baseline does not use convention labels, culture labels, race, ethnicity, nationality, identity, or birthplace. It only compares two name strings using normalized text similarity and phonetic similarity.

## Dataset

The first synthetic test batch is committed at `data/week2_name_pairs.csv`.

- Rows: 240
- Convention families: 12
- Labels: positive and negative match pairs
- Generator: `src/name_origin/build_week2_pairs.py`

The dataset is grouped by convention family so the baseline can be evaluated overall and by name-structure category.

## Baseline Method

The baseline matcher is implemented in `src/name_origin/baseline_matcher.py`.

Normalization:
- ASCII folding with `Unidecode`
- lowercase conversion
- punctuation removal
- whitespace normalization

Scores:
- RapidFuzz ratio
- RapidFuzz token sort ratio
- RapidFuzz token set ratio
- Jellyfish Jaro-Winkler similarity
- Jellyfish Metaphone encoding with token-set comparison

Decision rule:
- final score = max component score
- match if score >= 0.84

## Current Results

Command:

```bash
python3 -m src.name_origin.evaluate_baseline
```

Summary:

```text
overall: precision=0.51 recall=0.79 f1=0.62 accuracy=0.50
tp=98, fp=95, tn=21, fn=26
```

Per-family F1:

```text
arabic_patronymic_chain: 0.69
chinese_romanization: 0.67
east_asian_family_first: 0.69
hyphenated_multiword_surname: 0.71
mononym: 0.58
nicknames_diminutives: 0.43
particles: 0.67
slavic_patronymic: 0.35
south_indian_initials: 0.35
spanish_compound_surnames: 0.75
transliteration_variants: 0.89
western_given_surname: 0.48
```

## Interpretation

The baseline has decent recall but weak precision. It often marks two names as a match when they share a surname, particle, patronymic chain, or major token overlap. It also misses valid matches involving initials, nicknames, and some romanization variants.

This is useful: it creates a measurable target for the later convention-aware matcher. The smart matcher should improve precision for false positives such as shared surnames and improve recall for false negatives such as initials, nicknames, and patronymic abbreviations.

## Known Baseline Failure Modes

- Treats token overlap as strong evidence even when the given name changes.
- Overmatches names with shared surnames or particles.
- Undermatches formal names against initials.
- Undermatches formal names against nicknames.
- Does not understand patronymic roles.
- Does not understand which surname tokens are primary or secondary.
- Does not apply transliteration tables beyond rough ASCII folding and phonetic scoring.

## Next Step

Week 3 should design the convention classifier and labeled train/validation/test split. The baseline report from Week 2 should remain frozen as the comparison target.
