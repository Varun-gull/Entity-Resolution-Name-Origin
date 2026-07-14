# Holdout Evaluation Report

Dataset: `data/holdout_name_pairs.csv`

This holdout dataset uses the same CSV schema as the main name-pair evaluation files, but it is separate from the earlier Week 2/Week 6 datasets.
Use it to test the current matcher and identify new rules that would improve accuracy.

## Independent Holdout Dataset

Rows: 96

- Baseline: precision=0.51, recall=0.88, F1=0.65, accuracy=0.52
- Convention-aware: precision=0.67, recall=0.94, F1=0.78, accuracy=0.74
- F1 lift: +0.14

### Error Uniformity

| Measure | Baseline | Convention-aware |
| --- | ---: | ---: |
| Error-rate range across families | 0.62 | 0.50 |
| Error-rate stdev across families | 0.17 | 0.17 |

### Per-Family Lift

| Family | Rows | Baseline F1 | Smart F1 | Lift | Baseline error | Smart error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| arabic_patronymic_chain | 8 | 0.80 | 0.80 | +0.00 | 0.25 | 0.25 |
| chinese_romanization | 8 | 0.40 | 0.57 | +0.17 | 0.75 | 0.38 |
| east_asian_family_first | 8 | 0.67 | 0.80 | +0.13 | 0.50 | 0.25 |
| hyphenated_or_compound_surname | 8 | 0.67 | 0.67 | +0.00 | 0.50 | 0.50 |
| mononym | 8 | 0.67 | 0.67 | +0.00 | 0.50 | 0.50 |
| nicknames_diminutives | 8 | 0.60 | 0.89 | +0.29 | 0.50 | 0.12 |
| particles | 8 | 0.67 | 1.00 | +0.33 | 0.50 | 0.00 |
| slavic_patronymic | 8 | 0.40 | 0.73 | +0.33 | 0.75 | 0.38 |
| south_indian_initials | 8 | 0.73 | 0.80 | +0.07 | 0.38 | 0.25 |
| spanish_compound_surnames | 8 | 0.67 | 0.73 | +0.06 | 0.50 | 0.38 |
| transliteration_variants | 8 | 0.86 | 1.00 | +0.14 | 0.12 | 0.00 |
| western_given_surname | 8 | 0.67 | 0.86 | +0.19 | 0.50 | 0.12 |

## Current Misses To Investigate

- Baseline accuracy: `0.52`
- Convention-aware accuracy: `0.74`
- Missed rows: `25`

| Family | Pair | Expected | Predicted | Baseline score | Smart score | Rule |
| --- | --- | --- | --- | ---: | ---: | --- |
| western_given_surname | Jonathan Miller vs Jon Miller | match | no match | 0.92 | 0.40 | token_role_guard |
| spanish_compound_surnames | Isabel Romero Vargas vs Isabel Romero Vega | no match | match | 0.95 | 0.95 | baseline |
| spanish_compound_surnames | Javier Torres Molina vs Javier Torres Moreno | no match | match | 0.94 | 0.94 | baseline |
| spanish_compound_surnames | Ana Suarez Rojas vs Ana Sanchez Rojas | no match | match | 0.91 | 0.91 | baseline |
| arabic_patronymic_chain | Mariam bint Yusuf vs Mariam bint Idris | no match | match | 0.91 | 0.91 | baseline |
| arabic_patronymic_chain | Khalid al Mansour vs Khalid al Nasser | no match | match | 0.96 | 0.96 | baseline |
| east_asian_family_first | Park Seo Joon vs Park Seo Yeon | no match | match | 0.94 | 0.94 | baseline |
| east_asian_family_first | Nguyen Van An vs Nguyen Van Binh | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Alexei Sergeevich Ivanov vs Alexei Petrovich Ivanov | no match | match | 0.89 | 0.89 | baseline |
| slavic_patronymic | Elena Petrovna Sokolova vs Elena Petrova Sokolova | no match | match | 0.99 | 0.99 | baseline |
| slavic_patronymic | Nikolai Ivanovich Morozov vs Nikolai Ivanovich Orlov | no match | match | 0.97 | 0.97 | baseline |
| south_indian_initials | S. P. Balasubrahmanyam vs S. R. Balasubrahmanyam | no match | match | 0.95 | 0.95 | baseline |
| south_indian_initials | M. S. Swaminathan vs M. K. Swaminathan | no match | match | 0.95 | 0.95 | baseline |
| mononym | Plato vs Platon | no match | match | 0.97 | 0.97 | baseline |
| mononym | Sukarno vs Suharto | no match | match | 0.85 | 0.85 | baseline |
| mononym | Voltaire vs Voltairine | no match | match | 0.96 | 0.96 | baseline |
| mononym | Rihanna vs Rhiannon | no match | match | 0.86 | 0.86 | baseline |
| hyphenated_or_compound_surname | Ana Lopez-Garcia vs Ana Lopez-Martin | no match | match | 0.93 | 0.93 | baseline |
| hyphenated_or_compound_surname | Jean Paul Sartre vs Jean Pierre Sartre | no match | match | 0.90 | 0.90 | baseline |
| hyphenated_or_compound_surname | Marie Claire Dubois vs Marie Claude Dubois | no match | match | 0.92 | 0.92 | baseline |
| hyphenated_or_compound_surname | Smith-Jones Taylor vs Smith-Brown Taylor | no match | match | 0.93 | 0.93 | baseline |
| chinese_romanization | Zhou Rongfa vs Chow Yun Fat | match | no match | 0.69 | 0.69 | baseline |
| chinese_romanization | Sun Yat Sen vs Sun Zhongshan | match | no match | 0.61 | 0.61 | baseline |
| chinese_romanization | Hsiao Ming vs Hsiao Meng | no match | match | 1.00 | 1.00 | romanization_variant |
| nicknames_diminutives | Elizabeth Martin vs Eliza Morton | no match | match | 0.89 | 0.89 | baseline |
