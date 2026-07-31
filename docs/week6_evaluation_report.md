# Week 6 Evaluation Report

This report compares the origin-blind baseline with the convention-aware matcher.
The synthetic section is the scaled Week 6 benchmark. The real slice is reported separately from Wikidata and cross-script labels.

## Scaled Synthetic Benchmark

Rows: 12000

- Baseline: precision=0.52, recall=0.80, F1=0.63, accuracy=0.51
- Convention-aware: precision=0.70, recall=0.94, F1=0.81, accuracy=0.77
- F1 lift: +0.18

### Error Uniformity

| Measure | Baseline | Convention-aware |
| --- | ---: | ---: |
| Error-rate range across families | 0.65 | 0.45 |
| Error-rate stdev across families | 0.16 | 0.15 |

### Per-Family Lift

| Family | Rows | Baseline F1 | Smart F1 | Lift | Baseline error | Smart error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| arabic_patronymic_chain | 1000 | 0.69 | 0.75 | +0.06 | 0.40 | 0.30 |
| chinese_romanization | 1000 | 0.62 | 0.80 | +0.18 | 0.50 | 0.20 |
| east_asian_family_first | 1000 | 0.67 | 0.82 | +0.15 | 0.45 | 0.20 |
| hyphenated_multiword_surname | 1000 | 0.71 | 0.71 | +0.00 | 0.45 | 0.45 |
| mononym | 1000 | 0.61 | 0.61 | +0.00 | 0.45 | 0.45 |
| nicknames_diminutives | 1000 | 0.50 | 0.91 | +0.41 | 0.60 | 0.10 |
| particles | 1000 | 0.69 | 0.95 | +0.26 | 0.45 | 0.05 |
| slavic_patronymic | 1000 | 0.35 | 0.71 | +0.37 | 0.75 | 0.40 |
| south_indian_initials | 1000 | 0.42 | 0.86 | +0.44 | 0.70 | 0.15 |
| spanish_compound_surnames | 1000 | 0.75 | 0.75 | +0.00 | 0.40 | 0.40 |
| transliteration_variants | 1000 | 0.92 | 0.92 | +0.00 | 0.10 | 0.10 |
| western_given_surname | 1000 | 0.50 | 1.00 | +0.50 | 0.60 | 0.00 |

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
