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

Supplemental real-name sample:

- File: `data/wikidata_name_pairs.csv`
- Rows: 32
- Source: Wikidata labels and aliases from verified entity IDs
- Builder: `src/name_origin/build_wikidata_pairs.py`
- Purpose: real examples of aliases, native-script labels, and cross-script labels

The synthetic set remains the main benchmark because its labels and convention groups are controlled. The Wikidata set is a supplemental sanity check against real labels and aliases.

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

Supplemental Wikidata sample command:

```bash
python3 -m src.name_origin.evaluate_baseline data/wikidata_name_pairs.csv
```

Supplemental Wikidata summary:

```text
overall: precision=1.00 recall=0.52 f1=0.68 accuracy=0.56
tp=15, fp=0, tn=3, fn=14
```

The real-name sample shows a different failure shape: the baseline is conservative on cross-script labels. It avoids false positives in this small sample, but misses real matches such as Latin-vs-Arabic, Latin-vs-Chinese, and mononym-vs-full-legal-name pairs.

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
- Undermatches cross-script Wikidata labels when ASCII folding is not enough.
- Does not understand patronymic roles.
- Does not understand which surname tokens are primary or secondary.
- Does not apply transliteration tables beyond rough ASCII folding and phonetic scoring.

## Week 3 Convention Detector

### Objective

Week 3 starts the convention-aware layer with a rules-first detector. The detector describes structural signals in a name string. It does not infer nationality, race, ethnicity, culture, identity, birthplace, or citizenship.

### Implementation

File: `src/name_origin/convention_detector.py`

The detector reuses:

- `normalize_name` from the Week 2 baseline matcher
- `detect_script` from the Week 1 script detector

It returns a `ConventionDetection` object with:

- dominant script
- script counts
- whether transliteration may be needed
- token count
- initials signal
- particle signal
- patronymic-marker signal
- hyphenated-token signal
- comma-order signal
- mononym signal
- possible family-name-first signal
- detected structural families
- plain-language explanation

### Detected Signals

Current rules:

- `initial_based`: detects initials such as `R. Madhavan` or `V. V. Putin`
- `patronymic_marker`: detects markers such as `bin`, `ibn`, `bint`, and `bt`
- `particle`: detects particles such as `van`, `de`, `del`, `al`, `bin`, and `bint`
- `hyphenated_or_compound_surname`: detects hyphenated tokens such as `Lopez-Garcia`
- `surname_first_comma_order`: detects comma order such as `Einstein, Albert`
- `mononym`: detects single-token names such as `Pele`
- `possible_family_name_first`: detects Han/Hangul/Japanese scripts or a small list of family-name-first candidates
- `script_or_transliteration`: detects non-Latin or mixed-script names
- `western_given_surname_candidate`: fallback when no special structural signals are detected

### Example

Command:

```bash
python3 -m src.name_origin.convention_detector "Mohammed bin Salman" "R. Madhavan" "习近平"
```

Example output:

```text
Mohammed bin Salman
  families: patronymic_marker, particle
  explanation: dominant script is Latin; contains a name particle; contains a patronymic marker.
```

### Why This Matters

The Week 2 baseline uses one origin-blind threshold for every name pair. That is useful for comparison, but it fails in predictable ways:

- initials are often missed
- nicknames are often missed
- patronymics are overmatched or undermatched
- particles can create false positives
- cross-script labels need transliteration handling

The Week 3 detector creates the signals needed for convention-aware rule dispatch. The next matcher can use these structural signals to choose better scoring rules without using nationality or culture.

### Verification

Tests:

```bash
python3 -m unittest discover tests
```

Current result:

```text
Ran 24 tests
OK
```

### Detector Accuracy Report

Command:

```bash
python3 -m src.name_origin.evaluate_convention_detector
```

Validation set:

- File: `data/convention_detector_validation.csv`
- Rows: 30
- Labels: hand-labeled structural families
- Multi-label examples allowed, such as `patronymic_marker|particle`

Current result:

```text
overall accuracy: 0.97
```

Per-family accuracy:

```text
hyphenated_or_compound_surname: 1.00
initial_based: 1.00
mononym: 1.00
particle: 1.00
patronymic_marker: 1.00
possible_family_name_first: 0.80
script_or_transliteration: 1.00
surname_first_comma_order: 1.00
western_given_surname_candidate: 1.00
```

Known miss:

```text
Zhang Wei 张伟
expected: possible_family_name_first, script_or_transliteration
detected: script_or_transliteration
```

This miss is useful: the current detector recognizes the mixed script but does not infer family-name-first structure once Latin and Han scripts are combined in one string.

## Week 4 Convention-Aware Rules

### Objective

Week 4 combines the origin-blind baseline with the Week 3 structure detector. The goal is to make better match decisions using name-structure signals, not nationality, race, ethnicity, culture, birthplace, identity, or citizenship.

### Implementation

Files:

- `src/name_origin/convention_aware_matcher.py`
- `src/name_origin/evaluate_convention_aware.py`

The convention-aware matcher:

1. runs the Week 2 baseline matcher
2. runs the Week 3 convention detector on both names
3. applies targeted structural rules
4. returns a score, decision, rule name, and explanation

### Rules

Current rules:

- `initial_expansion`: raises score when initials align with expanded tokens
- `nickname_normalization`: raises score for a small controlled nickname map
- `family_name_order`: raises score when tokens match after family/given reversal
- `particle_folding`: raises score after folding particles such as `van`, `de`, or `al`
- `patronymic_marker_folding`: raises score after folding markers such as `bin`, `ibn`, or `bint`
- `compound_surname_overlap`: raises score when given name and compound surname tokens overlap
- `token_role_guard`: lowers obvious false positives with shared surname/different given name or shared given name/different surname
- `transliteration_alias`: raises score for conservative known romanized aliases in cross-script pairs

The token-role guard is disabled for non-Latin/cross-script cases where transliteration is needed, because Latin token logic is not reliable there.

### Results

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
smart:    precision=1.00 recall=0.86 f1=0.93 accuracy=0.88
f1 lift:  +0.24
```

The transliteration alias layer improves cross-script Wikidata labels while keeping precision at 1.00 on this supplemental sample.

Broader cross-script evaluation:

```bash
python3 -m src.name_origin.evaluate_convention_aware data/cross_script_name_pairs.csv
```

```text
baseline: precision=1.00 recall=0.86 f1=0.92 accuracy=0.90
smart:    precision=1.00 recall=1.00 f1=1.00 accuracy=1.00
f1 lift:  +0.08
```

This 20-row set includes additional Cyrillic, Arabic, and Han examples beyond the Wikidata sample. It tests that the transliteration layer is not limited to only the original exact Wikidata rows.

### Example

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

```bash
python3 -m src.name_origin.convention_aware_matcher "Michael Jackson" "Майкл Джексон"
```

```text
Match: 1.00 (transliteration_alias)
baseline: No match 0.77
explanation: Compared conservative romanized aliases for cross-script names.
```

## Next Step

The next improvement should evaluate a larger external transliteration library or learned transliteration model. The current layer now combines generic romanization helpers with a conservative alias table, but broader language coverage will require more than hand-maintained mappings.
