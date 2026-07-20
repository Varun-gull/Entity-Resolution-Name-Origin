# Public Data Source Plan

## Purpose

Use public, auditable name data to replace or supplement synthetic examples wherever it helps the matcher. The goal is still name-structure matching only: the pipeline should describe initials, particles, surname order, transliteration, aliases, and token roles. It should not infer race, ethnicity, nationality, birthplace, religion, identity, or personal background.

## Data Guardrails

- Use public data to model name strings and name structures, not people.
- Keep labels tied to entity-resolution facts: same entity/alias means `match`, deliberately different entity means `no match`.
- For Census and SSA data, use frequency fields only. Do not use race, ethnicity, sex, or demographic fields for matching decisions.
- Store generated datasets in the same pairwise schema already used by `data/week2_name_pairs.csv`, `data/week6_name_pairs.csv`, and `data/holdout_name_pairs.csv`.
- Cache downloaded or queried data outputs so evaluation is reproducible.
- Keep every public-source builder deterministic with a fixed seed and clear source notes.

## Source Map

| Convention or signal | Public source | What to extract | How it improves the matcher | Caveat |
| --- | --- | --- | --- | --- |
| Cross-script aliases and transliteration variants | Wikidata labels and aliases | Same-entity labels across scripts, romanized aliases, alternate spellings | Builds real match pairs such as native-script vs Latin-script names and hard negatives from different entities | Labels are uneven by language and entity popularity |
| Mononyms and alternate public names | Wikidata labels and aliases | Single-token public names, stage names, aliases, official labels | Improves mononym handling and alias recovery without hand-writing every example | Public figures are not representative of all names |
| Name order and locale formatting | Unicode CLDR Person Names / UTS #35 | Locale name-field order, surname/given formatting patterns, name particles where available | Validates rule choices for family-name-first, surname placement, and particle handling | CLDR is a rules/reference source, not a person-record dataset |
| Surname frequency priors | US Census 2010 surnames | Surname strings and frequency/rank only | Helps detect when a shared last name is weak evidence by itself, reducing false positives | Use surname frequency only; ignore demographic columns |
| Given-name frequency priors | SSA baby names | Given-name strings and counts by year | Helps separate likely given names from likely surnames and improves given-name/surname role checks | US-focused, so it should be a prior, not a global truth |
| Nicknames and aliases | Wikidata aliases plus `carltonnorthern/nicknames` | Known public aliases and common short forms | Expands pairs like `Robert Smith` vs `Bob Smith` using explainable alias tables | Current repo uses a focused Apache-2.0 subset |
| Conceptual naming rules | W3C Personal Names Around the World | Qualitative examples of global naming variation | Keeps taxonomy and explanations grounded in real naming-system issues | Reference only; not a benchmark dataset |

## Near-Term Implementation Order

1. Expand the Wikidata builder so it can generate larger same-entity alias pairs and different-entity hard negatives.
2. Add a Census surname-frequency loader for surname-prior features and shared-surname false-positive guards.
3. Add an SSA given-name-frequency loader for given-name priors and initial/given-name role checks.
4. Use CLDR as a validation source for name-order, formatting, and particle rules.
5. Add source coverage counts to the evaluation reports so a reviewer can see how much of each convention family is public-derived versus synthetic.

## Current Repo Coverage

- `src/name_origin/build_wikidata_pairs.py` already creates a small static Wikidata-style alias set.
- `data/wikidata_name_pairs.csv` is already used as a supplemental public-data-style evaluation slice.
- `data/cross_script_name_pairs.csv` tests transliteration and script handling.
- `data/holdout_name_pairs.csv` is synthetic, balanced, and independent; it remains useful for repeatable stress testing while public datasets are expanded.
- `data/public_nicknames.csv` contains a focused Apache-2.0 nickname/diminutive subset from `carltonnorthern/nicknames`, loaded by `src/name_origin/nickname_aliases.py`.
- `data/public_name_frequencies.csv` contains a focused public frequency-prior seed from US Census surnames and SSA given-name rankings, loaded by `src/name_origin/name_frequency_priors.py`.

## Example Commands

```bash
python3 -m src.name_origin.build_wikidata_pairs
python3 -m src.name_origin.evaluate_convention_aware data/wikidata_name_pairs.csv
python3 -m src.name_origin.evaluate_convention_aware data/cross_script_name_pairs.csv
python3 -m src.name_origin.convention_aware_matcher "Margaret Hill" "Peggy Hill"
python3 -m src.name_origin.convention_aware_matcher "Olivia Smith" "Olivia Johnson"
```

## Manager Summary

The project can use public data, but each source should be used for a specific name-structure purpose. Wikidata is best for aliases and cross-script labels, CLDR is best for validating naming rules, Census surnames and SSA baby names are useful as frequency priors, and W3C is a conceptual reference. The system should never use these sources to infer personal identity or demographics.
