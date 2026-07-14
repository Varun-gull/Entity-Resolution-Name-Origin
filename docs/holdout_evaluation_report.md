# Holdout Evaluation Report

Dataset: `data/holdout_name_pairs.csv`

This holdout dataset uses the same CSV schema as the main name-pair evaluation files, but it is separate from the earlier Week 2/Week 6 datasets.
Use it to test the current matcher and identify new rules that would improve accuracy.

## Independent Holdout Dataset

Rows: 1200

- Baseline: precision=0.61, recall=0.86, F1=0.72, accuracy=0.66
- Convention-aware: precision=0.76, recall=0.92, F1=0.83, accuracy=0.81
- F1 lift: +0.11

### Error Uniformity

| Measure | Baseline | Convention-aware |
| --- | ---: | ---: |
| Error-rate range across families | 0.69 | 0.50 |
| Error-rate stdev across families | 0.19 | 0.20 |

### Per-Family Lift

| Family | Rows | Baseline F1 | Smart F1 | Lift | Baseline error | Smart error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| arabic_patronymic_chain | 100 | 0.74 | 0.79 | +0.05 | 0.35 | 0.26 |
| chinese_romanization | 100 | 0.70 | 0.92 | +0.22 | 0.43 | 0.09 |
| east_asian_family_first | 100 | 0.76 | 1.00 | +0.24 | 0.32 | 0.00 |
| hyphenated_multiword_surname | 100 | 0.67 | 0.67 | +0.00 | 0.49 | 0.49 |
| mononym | 100 | 0.93 | 0.93 | +0.00 | 0.08 | 0.08 |
| nicknames_diminutives | 100 | 0.73 | 1.00 | +0.27 | 0.23 | 0.00 |
| particles | 100 | 0.77 | 0.99 | +0.22 | 0.30 | 0.01 |
| slavic_patronymic | 100 | 0.47 | 0.67 | +0.19 | 0.69 | 0.50 |
| south_indian_initials | 100 | 0.30 | 0.96 | +0.67 | 0.62 | 0.04 |
| spanish_compound_surnames | 100 | 0.72 | 0.78 | +0.06 | 0.38 | 0.28 |
| transliteration_variants | 100 | 1.00 | 0.00 | -1.00 | 0.00 | 0.50 |
| western_given_surname | 100 | 0.80 | 1.00 | +0.20 | 0.21 | 0.00 |

## Current Misses To Investigate

- Baseline accuracy: `0.66`
- Convention-aware accuracy: `0.81`
- Missed rows: `225`

| Family | Pair | Expected | Predicted | Baseline score | Smart score | Rule |
| --- | --- | --- | --- | ---: | ---: | --- |
| arabic_patronymic_chain | Rami ibn Sharif vs Samir ibn Sharif | no match | match | 0.93 | 0.93 | patronymic_marker_folding |
| arabic_patronymic_chain | Fadi bint Haddad vs Fadi bint Rahman | no match | match | 0.91 | 0.91 | baseline |
| arabic_patronymic_chain | Hana bint Masri vs Hana bint Sabbagh | no match | match | 0.88 | 0.88 | baseline |
| arabic_patronymic_chain | Jamal bint Qasim vs Jamal bint Tamimi | no match | match | 0.93 | 0.93 | baseline |
| arabic_patronymic_chain | Karim bint Rahman vs Karim bint Yassin | no match | match | 0.91 | 0.91 | baseline |
| arabic_patronymic_chain | Lina bint Sabbagh vs Lina bint Zahran | no match | match | 0.90 | 0.90 | baseline |
| arabic_patronymic_chain | Mazen bint Tamimi vs Mazen bint Khatib | no match | match | 0.92 | 0.92 | baseline |
| arabic_patronymic_chain | Nadia bint Yassin vs Nadia bint Nasser | no match | match | 0.94 | 0.94 | baseline |
| arabic_patronymic_chain | Rami bint Zahran vs Rami bint Mansour | no match | match | 0.90 | 0.90 | baseline |
| arabic_patronymic_chain | Samir bint Khatib vs Samir bint Sharif | no match | match | 0.93 | 0.93 | baseline |
| arabic_patronymic_chain | Tariq bint Nasser vs Tariq bint Khalil | no match | match | 0.88 | 0.88 | baseline |
| arabic_patronymic_chain | Zain bint Mansour vs Zain bint Fahmi | no match | match | 0.88 | 0.88 | baseline |
| arabic_patronymic_chain | Amira bint Sharif vs Amira bint Rashid | no match | match | 0.95 | 0.95 | baseline |
| arabic_patronymic_chain | Bilal bint Khalil vs Bilal bint Salem | no match | match | 0.92 | 0.92 | baseline |
| arabic_patronymic_chain | Farid bint Fahmi vs Farid bint Haddad | no match | match | 0.90 | 0.90 | baseline |
| arabic_patronymic_chain | Leila bint Rashid vs Leila bint Masri | no match | match | 0.95 | 0.95 | baseline |
| arabic_patronymic_chain | Noura bint Salem vs Noura bint Qasim | no match | match | 0.94 | 0.94 | baseline |
| arabic_patronymic_chain | Adel bint Haddad vs Adel bint Rahman | no match | match | 0.91 | 0.91 | baseline |
| arabic_patronymic_chain | Basma bint Masri vs Basma bint Sabbagh | no match | match | 0.89 | 0.89 | baseline |
| arabic_patronymic_chain | Dalia bint Qasim vs Dalia bint Tamimi | no match | match | 0.93 | 0.93 | baseline |
| arabic_patronymic_chain | Emir bint Rahman vs Emir bint Yassin | no match | match | 0.90 | 0.90 | baseline |
| arabic_patronymic_chain | Fadi bint Sabbagh vs Fadi bint Zahran | no match | match | 0.90 | 0.90 | baseline |
| arabic_patronymic_chain | Hana bint Tamimi vs Hana bint Khatib | no match | match | 0.91 | 0.91 | baseline |
| arabic_patronymic_chain | Jamal bint Yassin vs Jamal bint Nasser | no match | match | 0.94 | 0.94 | baseline |
| arabic_patronymic_chain | Karim bint Zahran vs Karim bint Mansour | no match | match | 0.91 | 0.91 | baseline |
| arabic_patronymic_chain | Lina bint Khatib vs Lina bint Sharif | no match | match | 0.93 | 0.93 | baseline |
| chinese_romanization | Zhang An vs Zhang De | no match | match | 0.90 | 1.00 | particle_folding |
| chinese_romanization | Hsiao De vs Hsiao Hao | no match | match | 0.88 | 1.00 | particle_folding |
| chinese_romanization | Chang De vs Chang Hao | no match | match | 0.88 | 1.00 | particle_folding |
| chinese_romanization | Hsiao An vs Hsiao De | no match | match | 0.90 | 1.00 | particle_folding |
| chinese_romanization | Liang De vs Liang Hao | no match | match | 0.88 | 1.00 | particle_folding |
| chinese_romanization | Chang An vs Chang De | no match | match | 0.90 | 1.00 | particle_folding |
| chinese_romanization | Tang De vs Tang Hao | no match | match | 0.87 | 1.00 | particle_folding |
| chinese_romanization | Chou Lan vs Chou An | no match | match | 0.97 | 0.97 | romanization_variant |
| chinese_romanization | Liang An vs Liang De | no match | match | 0.90 | 1.00 | particle_folding |
| hyphenated_multiword_surname | Adrian Alden-Iverson vs Adrian Alden-Keller | no match | match | 0.91 | 0.91 | baseline |
| hyphenated_multiword_surname | Bianca Bennett-Keller vs Bianca Bennett-Larkin | no match | match | 0.93 | 0.93 | baseline |
| hyphenated_multiword_surname | Caleb Caldwell-Larkin vs Caleb Caldwell-Mercer | no match | match | 0.90 | 0.90 | baseline |
| hyphenated_multiword_surname | Diana Donovan-Mercer vs Diana Donovan-Norris | no match | match | 0.92 | 0.92 | baseline |
| hyphenated_multiword_surname | Elias Ellis-Norris vs Elias Ellis-Osborne | no match | match | 0.93 | 0.93 | baseline |
| hyphenated_multiword_surname | Farah Foster-Osborne vs Farah Foster-Porter | no match | match | 0.93 | 0.93 | baseline |
| hyphenated_multiword_surname | Gavin Granger-Porter vs Gavin Granger-Quincy | no match | match | 0.88 | 0.88 | baseline |
| hyphenated_multiword_surname | Helena Hale-Quincy vs Helena Hale-Roswell | no match | match | 0.86 | 0.86 | baseline |
| hyphenated_multiword_surname | Iris Iverson-Roswell vs Iris Iverson-Sterling | no match | match | 0.92 | 0.92 | baseline |
| hyphenated_multiword_surname | Julian Keller-Sterling vs Julian Keller-Talbot | no match | match | 0.91 | 0.91 | baseline |
| hyphenated_multiword_surname | Keira Larkin-Talbot vs Keira Larkin-Underwood | no match | match | 0.87 | 0.87 | baseline |
| hyphenated_multiword_surname | Leon Mercer-Underwood vs Leon Mercer-Voss | no match | match | 0.89 | 0.89 | baseline |
| hyphenated_multiword_surname | Maya Norris-Voss vs Maya Norris-Whitaker | no match | match | 0.87 | 0.87 | baseline |
| hyphenated_multiword_surname | Nolan Osborne-Whitaker vs Nolan Osborne-York | no match | match | 0.91 | 0.91 | baseline |
| hyphenated_multiword_surname | Olivia Porter-York vs Olivia Porter-Zimmer | no match | match | 0.92 | 0.92 | baseline |
| hyphenated_multiword_surname | Priya Quincy-Zimmer vs Priya Quincy-Archer | no match | match | 0.90 | 0.90 | baseline |
| hyphenated_multiword_surname | Quinn Roswell-Archer vs Quinn Roswell-Baxter | no match | match | 0.93 | 0.93 | baseline |
| hyphenated_multiword_surname | Rafael Sterling-Baxter vs Rafael Sterling-Carver | no match | match | 0.93 | 0.93 | baseline |
| hyphenated_multiword_surname | Selena Talbot-Carver vs Selena Talbot-Dalton | no match | match | 0.90 | 0.90 | baseline |
| hyphenated_multiword_surname | Tobias Underwood-Dalton vs Tobias Underwood-Emerson | no match | match | 0.92 | 0.92 | baseline |
| hyphenated_multiword_surname | Uma Voss-Emerson vs Uma Voss-Finley | no match | match | 0.87 | 0.87 | baseline |
| hyphenated_multiword_surname | Victor Whitaker-Finley vs Victor Whitaker-Garrison | no match | match | 0.91 | 0.91 | baseline |
| hyphenated_multiword_surname | Willa York-Garrison vs Willa York-Huxley | no match | match | 0.85 | 0.85 | baseline |
| hyphenated_multiword_surname | Xavier Zimmer-Huxley vs Xavier Zimmer-Irving | no match | match | 0.88 | 0.88 | baseline |
| hyphenated_multiword_surname | Yara Archer-Irving vs Yara Archer-Jacobs | no match | match | 0.87 | 0.87 | baseline |
| hyphenated_multiword_surname | Adrian Maya Baxter vs Adrian Nolan Baxter | no match | match | 0.91 | 0.91 | baseline |
| hyphenated_multiword_surname | Bianca Nolan Carver vs Bianca Olivia Carver | no match | match | 0.91 | 0.91 | baseline |
| hyphenated_multiword_surname | Caleb Olivia Dalton vs Caleb Priya Dalton | no match | match | 0.88 | 0.88 | baseline |
| hyphenated_multiword_surname | Diana Priya Emerson vs Diana Quinn Emerson | no match | match | 0.89 | 0.89 | baseline |
| hyphenated_multiword_surname | Farah Rafael Garrison vs Farah Selena Garrison | no match | match | 0.91 | 0.91 | baseline |
| hyphenated_multiword_surname | Gavin Selena Huxley vs Gavin Tobias Huxley | no match | match | 0.86 | 0.86 | baseline |
| hyphenated_multiword_surname | Helena Tobias Irving vs Helena Uma Irving | no match | match | 0.89 | 0.89 | baseline |
| hyphenated_multiword_surname | Iris Uma Jacobs vs Iris Victor Jacobs | no match | match | 0.86 | 0.86 | baseline |
| hyphenated_multiword_surname | Julian Victor Kendall vs Julian Willa Kendall | no match | match | 0.87 | 0.87 | baseline |
| hyphenated_multiword_surname | Keira Willa Langford vs Keira Xavier Langford | no match | match | 0.88 | 0.88 | baseline |
| hyphenated_multiword_surname | Leon Xavier Marlow vs Leon Yara Marlow | no match | match | 0.92 | 0.92 | baseline |
| hyphenated_multiword_surname | Maya Yara Norwood vs Maya Zane Norwood | no match | match | 0.92 | 0.92 | baseline |
| hyphenated_multiword_surname | Nolan Zane Oakley vs Nolan Amara Oakley | no match | match | 0.89 | 0.89 | baseline |
| hyphenated_multiword_surname | Olivia Amara Prescott vs Olivia Bruno Prescott | no match | match | 0.89 | 0.89 | baseline |
| hyphenated_multiword_surname | Priya Bruno Ridley vs Priya Celine Ridley | no match | match | 0.86 | 0.86 | baseline |
| hyphenated_multiword_surname | Quinn Celine Sawyer vs Quinn Dario Sawyer | no match | match | 0.87 | 0.87 | baseline |
| hyphenated_multiword_surname | Rafael Dario Thorne vs Rafael Elena Thorne | no match | match | 0.88 | 0.88 | baseline |
| hyphenated_multiword_surname | Selena Elena Vaughn vs Selena Felix Vaughn | no match | match | 0.90 | 0.90 | baseline |
| hyphenated_multiword_surname | Tobias Felix Winslow vs Tobias Gia Winslow | no match | match | 0.90 | 0.90 | baseline |
| hyphenated_multiword_surname | Uma Gia Yates vs Uma Hugo Yates | no match | match | 0.91 | 0.91 | baseline |
| hyphenated_multiword_surname | Victor Hugo Zeller vs Victor Ines Zeller | no match | match | 0.88 | 0.88 | baseline |
| hyphenated_multiword_surname | Willa Ines Briar vs Willa Jonas Briar | no match | match | 0.90 | 0.90 | baseline |
| hyphenated_multiword_surname | Xavier Jonas Crosby vs Xavier Kara Crosby | no match | match | 0.88 | 0.88 | baseline |
| hyphenated_multiword_surname | Yara Kara Dunbar vs Yara Luca Dunbar | no match | match | 0.90 | 0.90 | baseline |
| mononym | Adele vs Adelle | no match | match | 1.00 | 1.00 | baseline |
| mononym | Bjork vs Bjorn | no match | match | 0.92 | 0.92 | baseline |
| mononym | Kesha vs Keisha | no match | match | 1.00 | 1.00 | baseline |
| mononym | Pelé vs Peleus | no match | match | 0.93 | 0.93 | baseline |
| mononym | Sappho vs Sapphira | no match | match | 0.89 | 0.89 | baseline |
| mononym | Sting vs Sterling | no match | match | 0.90 | 0.90 | baseline |
| mononym | Teller vs Taylor | no match | match | 1.00 | 1.00 | baseline |
| mononym | Halsey vs Hadley | no match | match | 0.91 | 0.91 | baseline |
| particles | Julian von Jardin vs Julian von Neri | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Anton Antonovich Akimov vs Anton Egorovich Akimov | no match | match | 0.91 | 0.91 | baseline |
| slavic_patronymic | Boris Borisovich Belov vs Boris Ivanovich Belov | no match | match | 0.88 | 0.88 | baseline |
| slavic_patronymic | Daria Dmitrievich Chernov vs Daria Kirillovich Chernov | no match | match | 0.92 | 0.92 | baseline |
| slavic_patronymic | Egor Egorovich Danilov vs Egor Mikhailovich Danilov | no match | match | 0.85 | 0.85 | baseline |
| slavic_patronymic | Galina Ivanovich Egorov vs Galina Nikolaevich Egorov | no match | match | 0.92 | 0.92 | baseline |
| slavic_patronymic | Irina Kirillovich Fedorov vs Irina Pavlovich Fedorov | no match | match | 0.92 | 0.92 | baseline |
| slavic_patronymic | Kirill Mikhailovich Gromov vs Kirill Romanovich Gromov | no match | match | 0.88 | 0.88 | baseline |
| slavic_patronymic | Larisa Nikolaevich Karpov vs Larisa Sergeevich Karpov | no match | match | 0.87 | 0.87 | baseline |
| slavic_patronymic | Mikhail Pavlovich Lebedev vs Mikhail Viktorovich Lebedev | no match | match | 0.92 | 0.92 | baseline |
| slavic_patronymic | Nina Romanovich Makarov vs Nina Alexandrovna Makarov | no match | match | 0.86 | 0.86 | baseline |
| slavic_patronymic | Oleg Sergeevich Novikov vs Oleg Borisovna Novikov | no match | match | 0.84 | 0.84 | baseline |
| slavic_patronymic | Polina Viktorovich Orlov vs Polina Dmitrievna Orlov | no match | match | 0.85 | 0.85 | baseline |
| slavic_patronymic | Roman Alexandrovna Pavlov vs Roman Ivanovna Pavlov | no match | match | 0.87 | 0.87 | baseline |
| slavic_patronymic | Svetlana Borisovna Rudenko vs Svetlana Antonovich Rudenko | no match | match | 0.90 | 0.90 | baseline |
| slavic_patronymic | Viktor Dmitrievna Sorokin vs Viktor Borisovich Sorokin | no match | match | 0.86 | 0.86 | baseline |
| slavic_patronymic | Yelena Ivanovna Titov vs Yelena Dmitrievich Titov | no match | match | 0.84 | 0.84 | baseline |
| slavic_patronymic | Anton Antonovich Belov vs Anton Egorovich Belov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Boris Borisovich Chernov vs Boris Ivanovich Chernov | no match | match | 0.88 | 0.88 | baseline |
| slavic_patronymic | Daria Dmitrievich Danilov vs Daria Kirillovich Danilov | no match | match | 0.89 | 0.89 | baseline |
| slavic_patronymic | Egor Egorovich Egorov vs Egor Mikhailovich Egorov | no match | match | 0.84 | 0.84 | baseline |
| slavic_patronymic | Galina Ivanovich Fedorov vs Galina Nikolaevich Fedorov | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Irina Kirillovich Gromov vs Irina Pavlovich Gromov | no match | match | 0.89 | 0.89 | baseline |
| slavic_patronymic | Kirill Mikhailovich Karpov vs Kirill Romanovich Karpov | no match | match | 0.88 | 0.88 | baseline |
| slavic_patronymic | Larisa Nikolaevich Lebedev vs Larisa Sergeevich Lebedev | no match | match | 0.87 | 0.87 | baseline |
| slavic_patronymic | Mikhail Pavlovich Makarov vs Mikhail Viktorovich Makarov | no match | match | 0.88 | 0.88 | baseline |
| slavic_patronymic | Daria Nikolaevich Akimov vs Daria Nikolaevich Egorov | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Egor Pavlovich Belov vs Egor Pavlovich Fedorov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Galina Romanovich Chernov vs Galina Romanovich Gromov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Irina Sergeevich Danilov vs Irina Sergeevich Karpov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Kirill Viktorovich Egorov vs Kirill Viktorovich Lebedev | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Larisa Alexandrovna Fedorov vs Larisa Alexandrovna Makarov | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Mikhail Borisovna Gromov vs Mikhail Borisovna Novikov | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Nina Dmitrievna Karpov vs Nina Dmitrievna Orlov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Oleg Ivanovna Lebedev vs Oleg Ivanovna Pavlov | no match | match | 0.90 | 0.90 | baseline |
| slavic_patronymic | Polina Antonovich Makarov vs Polina Antonovich Rudenko | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Roman Borisovich Novikov vs Roman Borisovich Sorokin | no match | match | 0.95 | 0.95 | baseline |
| slavic_patronymic | Svetlana Dmitrievich Orlov vs Svetlana Dmitrievich Titov | no match | match | 0.95 | 0.95 | baseline |
| slavic_patronymic | Viktor Egorovich Pavlov vs Viktor Egorovich Akimov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Yelena Ivanovich Rudenko vs Yelena Ivanovich Belov | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Anton Kirillovich Sorokin vs Anton Kirillovich Chernov | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Boris Mikhailovich Titov vs Boris Mikhailovich Danilov | no match | match | 0.95 | 0.95 | baseline |
| slavic_patronymic | Daria Nikolaevich Belov vs Daria Nikolaevich Fedorov | no match | match | 0.95 | 0.95 | baseline |
| slavic_patronymic | Egor Pavlovich Chernov vs Egor Pavlovich Gromov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Galina Romanovich Danilov vs Galina Romanovich Karpov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Irina Sergeevich Egorov vs Irina Sergeevich Lebedev | no match | match | 0.92 | 0.92 | baseline |
| slavic_patronymic | Kirill Viktorovich Fedorov vs Kirill Viktorovich Makarov | no match | match | 0.93 | 0.93 | baseline |
| slavic_patronymic | Larisa Alexandrovna Gromov vs Larisa Alexandrovna Novikov | no match | match | 0.94 | 0.94 | baseline |
| slavic_patronymic | Mikhail Borisovna Karpov vs Mikhail Borisovna Orlov | no match | match | 0.95 | 0.95 | baseline |
| slavic_patronymic | Nina Dmitrievna Lebedev vs Nina Dmitrievna Pavlov | no match | match | 0.91 | 0.91 | baseline |
| slavic_patronymic | Oleg Ivanovna Makarov vs Oleg Ivanovna Rudenko | no match | match | 0.91 | 0.91 | baseline |
| south_indian_initials | A. Anand vs D. Anand | no match | match | 0.86 | 0.86 | nickname_normalization |
| south_indian_initials | B. Balan vs E. Balan | no match | match | 0.86 | 0.86 | nickname_normalization |
| south_indian_initials | D. Devan vs H. Devan | no match | match | 0.86 | 0.86 | nickname_normalization |
| south_indian_initials | J. Mohan vs M. Mohan | no match | match | 0.86 | 0.86 | nickname_normalization |
| spanish_compound_surnames | Alonso Alvarez Herrera vs Alonso Alvarez Ortega | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Beatriz Benitez Ibarra vs Beatriz Benitez Paredes | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Camila Castillo Jimenez vs Camila Castillo Quiroga | no match | match | 0.90 | 0.90 | baseline |
| spanish_compound_surnames | Diego Dominguez Ledesma vs Diego Dominguez Ramirez | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Esteban Escobar Mendoza vs Esteban Escobar Salcedo | no match | match | 0.93 | 0.93 | baseline |
| spanish_compound_surnames | Florencia Fuentes Navarro vs Florencia Fuentes Toledo | no match | match | 0.91 | 0.91 | baseline |
| spanish_compound_surnames | Guillermo Galindo Ortega vs Guillermo Galindo Valdez | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Hector Herrera Paredes vs Hector Herrera Zamora | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Ines Ibarra Quiroga vs Ines Ibarra Cabrera | no match | match | 0.88 | 0.88 | baseline |
| spanish_compound_surnames | Julieta Jimenez Ramirez vs Julieta Jimenez Montoya | no match | match | 0.90 | 0.90 | baseline |
| spanish_compound_surnames | Leandro Ledesma Salcedo vs Leandro Ledesma Vargas | no match | match | 0.91 | 0.91 | baseline |
| spanish_compound_surnames | Marisol Mendoza Toledo vs Marisol Mendoza Alvarez | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Nicolas Navarro Valdez vs Nicolas Navarro Benitez | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Paloma Ortega Zamora vs Paloma Ortega Castillo | no match | match | 0.91 | 0.91 | baseline |
| spanish_compound_surnames | Raquel Paredes Cabrera vs Raquel Paredes Dominguez | no match | match | 0.88 | 0.88 | baseline |
| spanish_compound_surnames | Santiago Quiroga Montoya vs Santiago Quiroga Escobar | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Teresa Ramirez Vargas vs Teresa Ramirez Fuentes | no match | match | 0.90 | 0.90 | baseline |
| spanish_compound_surnames | Valeria Salcedo Alvarez vs Valeria Salcedo Galindo | no match | match | 0.91 | 0.91 | baseline |
| spanish_compound_surnames | Ximena Toledo Benitez vs Ximena Toledo Herrera | no match | match | 0.90 | 0.90 | baseline |
| spanish_compound_surnames | Yolanda Valdez Castillo vs Yolanda Valdez Ibarra | no match | match | 0.90 | 0.90 | baseline |
| spanish_compound_surnames | Alonso Zamora Dominguez vs Alonso Zamora Jimenez | no match | match | 0.93 | 0.93 | baseline |
| spanish_compound_surnames | Beatriz Cabrera Escobar vs Beatriz Cabrera Ledesma | no match | match | 0.93 | 0.93 | baseline |
| spanish_compound_surnames | Camila Montoya Fuentes vs Camila Montoya Mendoza | no match | match | 0.92 | 0.92 | baseline |
| spanish_compound_surnames | Diego Vargas Galindo vs Diego Vargas Navarro | no match | match | 0.91 | 0.91 | baseline |
| spanish_compound_surnames | Esteban Alvarez Herrera vs Esteban Alvarez Ortega | no match | match | 0.93 | 0.93 | baseline |
| spanish_compound_surnames | Hector Escobar Mendoza vs Ines Escobar Mendoza | no match | match | 0.86 | 0.86 | nickname_normalization |
| spanish_compound_surnames | Ines Fuentes Navarro vs Julieta Fuentes Navarro | no match | match | 0.86 | 0.86 | nickname_normalization |
| spanish_compound_surnames | Hector Alvarez Herrera vs Ines Alvarez Herrera | no match | match | 0.86 | 0.86 | nickname_normalization |
| transliteration_variants | Amina Alden vs Ameena Alden | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Kareem Donovan vs Karim Donovan | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Sofia Granger vs Sofiya Granger | match | no match | 0.99 | 0.40 | token_role_guard |
| transliteration_variants | Sergey Keller vs Sergei Keller | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Dmitriy Norris vs Dmitri Norris | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Yakov Quincy vs Iakov Quincy | match | no match | 0.94 | 0.40 | token_role_guard |
| transliteration_variants | Maksim Talbot vs Maxim Talbot | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Aleksandr Whitaker vs Alexander Whitaker | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Nikolay Archer vs Nikolai Archer | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Fedor Dalton vs Fyodor Dalton | match | no match | 0.94 | 0.40 | token_role_guard |
| transliteration_variants | Amina Garrison vs Ameena Garrison | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Kareem Jacobs vs Karim Jacobs | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Sofia Marlow vs Sofiya Marlow | match | no match | 0.98 | 0.40 | token_role_guard |
| transliteration_variants | Sergey Prescott vs Sergei Prescott | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Dmitriy Thorne vs Dmitri Thorne | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Yakov Yates vs Iakov Yates | match | no match | 0.94 | 0.40 | token_role_guard |
| transliteration_variants | Maksim Crosby vs Maxim Crosby | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Aleksandr Fairfax vs Alexander Fairfax | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Nikolay Bennett vs Nikolai Bennett | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Fedor Ellis vs Fyodor Ellis | match | no match | 0.93 | 0.40 | token_role_guard |
| transliteration_variants | Amina Hale vs Ameena Hale | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Kareem Larkin vs Karim Larkin | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Sofia Osborne vs Sofiya Osborne | match | no match | 0.99 | 0.40 | token_role_guard |
| transliteration_variants | Sergey Roswell vs Sergei Roswell | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Dmitriy Underwood vs Dmitri Underwood | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Yakov York vs Iakov York | match | no match | 0.93 | 0.40 | token_role_guard |
| transliteration_variants | Maksim Baxter vs Maxim Baxter | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Aleksandr Emerson vs Alexander Emerson | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Nikolay Huxley vs Nikolai Huxley | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Fedor Kendall vs Fyodor Kendall | match | no match | 0.94 | 0.40 | token_role_guard |
| transliteration_variants | Amina Norwood vs Ameena Norwood | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Kareem Ridley vs Karim Ridley | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Sofia Vaughn vs Sofiya Vaughn | match | no match | 0.98 | 0.40 | token_role_guard |
| transliteration_variants | Sergey Zeller vs Sergei Zeller | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Dmitriy Dunbar vs Dmitri Dunbar | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Yakov Gable vs Iakov Gable | match | no match | 0.94 | 0.40 | token_role_guard |
| transliteration_variants | Maksim Caldwell vs Maxim Caldwell | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Aleksandr Foster vs Alexander Foster | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Nikolay Iverson vs Nikolai Iverson | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Fedor Mercer vs Fyodor Mercer | match | no match | 0.94 | 0.40 | token_role_guard |
| transliteration_variants | Amina Porter vs Ameena Porter | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Kareem Sterling vs Karim Sterling | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Sofia Voss vs Sofiya Voss | match | no match | 0.98 | 0.40 | token_role_guard |
| transliteration_variants | Sergey Zimmer vs Sergei Zimmer | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Dmitriy Carver vs Dmitri Carver | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Yakov Finley vs Iakov Finley | match | no match | 0.94 | 0.40 | token_role_guard |
| transliteration_variants | Maksim Irving vs Maxim Irving | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Aleksandr Langford vs Alexander Langford | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Nikolay Oakley vs Nikolai Oakley | match | no match | 1.00 | 0.40 | token_role_guard |
| transliteration_variants | Fedor Sawyer vs Fyodor Sawyer | match | no match | 0.93 | 0.40 | token_role_guard |
