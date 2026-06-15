# Week 3 Convention Detector

## Objective

Week 3 starts the convention-aware layer with a rules-first detector. The detector describes structural signals in a name string. It does not infer nationality, race, ethnicity, culture, identity, birthplace, or citizenship.

## Implementation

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

## Detected Signals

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

## Example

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

## Why This Matters

The Week 2 baseline uses one origin-blind threshold for every name pair. That is useful for comparison, but it fails in predictable ways:

- initials are often missed
- nicknames are often missed
- patronymics are overmatched or undermatched
- particles can create false positives
- cross-script labels need transliteration handling

The Week 3 detector creates the signals needed for the next layer: convention-aware rule dispatch. The next matcher can use these structural signals to choose better scoring rules without using nationality or culture.

## Verification

Tests:

```bash
python3 -m unittest discover tests
```

Current result:

```text
Ran 24 tests
OK
```
