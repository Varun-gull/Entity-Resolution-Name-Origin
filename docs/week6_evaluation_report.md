# Week 6 Evaluation Report

This report compares the origin-blind baseline with the convention-aware matcher.
The synthetic section is the scaled Week 6 benchmark. The real slice is reported separately from Wikidata and cross-script labels.

## Scaled Synthetic Benchmark

Rows: 6000

- Baseline: precision=0.51, recall=0.79, F1=0.62, accuracy=0.50
- Convention-aware: precision=0.65, recall=0.91, F1=0.76, accuracy=0.70
- F1 lift: +0.14

### Error Uniformity

| Measure | Baseline | Convention-aware |
| --- | ---: | ---: |
| Error-rate range across families | 0.60 | 0.50 |
| Error-rate stdev across families | 0.17 | 0.17 |

### Per-Family Lift

| Family | Rows | Baseline F1 | Smart F1 | Lift | Baseline error | Smart error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| arabic_patronymic_chain | 500 | 0.69 | 0.70 | +0.00 | 0.40 | 0.35 |
| chinese_romanization | 500 | 0.67 | 0.50 | -0.17 | 0.45 | 0.40 |
| east_asian_family_first | 500 | 0.69 | 0.82 | +0.13 | 0.40 | 0.20 |
| hyphenated_multiword_surname | 500 | 0.71 | 0.71 | +0.00 | 0.45 | 0.45 |
| mononym | 500 | 0.58 | 0.58 | +0.00 | 0.50 | 0.50 |
| nicknames_diminutives | 500 | 0.43 | 0.96 | +0.52 | 0.65 | 0.05 |
| particles | 500 | 0.67 | 0.67 | +0.00 | 0.50 | 0.50 |
| slavic_patronymic | 500 | 0.35 | 0.69 | +0.34 | 0.75 | 0.45 |
| south_indian_initials | 500 | 0.35 | 0.86 | +0.51 | 0.75 | 0.15 |
| spanish_compound_surnames | 500 | 0.75 | 0.75 | +0.00 | 0.40 | 0.40 |
| transliteration_variants | 500 | 0.89 | 0.89 | +0.00 | 0.15 | 0.15 |
| western_given_surname | 500 | 0.48 | 1.00 | +0.52 | 0.65 | 0.00 |

## Human-Checkable Real/Wikidata Slice

Rows: 52

- Baseline: precision=1.00, recall=0.63, F1=0.77, accuracy=0.69
- Convention-aware: precision=1.00, recall=0.91, F1=0.95, accuracy=0.92
- F1 lift: +0.18

### Error Uniformity

| Measure | Baseline | Convention-aware |
| --- | ---: | ---: |
| Error-rate range across families | 1.00 | 0.50 |
| Error-rate stdev across families | 0.36 | 0.21 |

### Per-Family Lift

| Family | Rows | Baseline F1 | Smart F1 | Lift | Baseline error | Smart error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| chinese_romanization | 7 | 0.60 | 1.00 | +0.40 | 0.57 | 0.00 |
| east_asian_family_first | 2 | 1.00 | 1.00 | +0.00 | 0.00 | 0.00 |
| hyphenated_multiword_surname | 3 | 1.00 | 1.00 | +0.00 | 0.00 | 0.00 |
| mononym | 4 | 0.40 | 0.67 | +0.27 | 0.75 | 0.50 |
| negative_cross_entity | 9 | 0.00 | 0.00 | +0.00 | 0.00 | 0.00 |
| particles | 1 | 1.00 | 1.00 | +0.00 | 0.00 | 0.00 |
| slavic_patronymic | 2 | 0.67 | 0.67 | +0.00 | 0.50 | 0.50 |
| transliteration_variants | 23 | 0.82 | 0.98 | +0.16 | 0.30 | 0.04 |
| western_given_surname | 1 | 0.00 | 1.00 | +1.00 | 1.00 | 0.00 |
