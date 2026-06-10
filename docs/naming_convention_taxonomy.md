# Naming Convention Taxonomy

## Objective

Document naming convention structures that affect entity resolution and name matching performance. This is the Week 1 taxonomy draft for the name-origin intelligence track.

## Design Principle

This taxonomy focuses on name structure, ordering, tokenization, transliteration, script, and matching behavior. It is not designed to infer race, ethnicity, nationality, identity, birthplace, or any protected attribute.

## Matching Signals In Scope

- Token order: whether family/given names appear first or last.
- Token role: given name, patronymic, surname, particle, initial, suffix, or mononym.
- Token preservation: whether particles, initials, hyphens, or compound surnames are retained, dropped, merged, or reordered.
- Script and transliteration: whether names appear in Latin or non-Latin scripts, and whether romanized variants should be compared.
- Abbreviation and aliases: whether initials, nicknames, or short forms should be treated as possible variants.

## Matching Signals Out Of Scope

- Predicting race, ethnicity, nationality, citizenship, birthplace, religion, or personal identity.
- Treating a convention family as a demographic label.
- Assuming that a naming pattern uniquely identifies a person or group.

---

## 1. Western Given Name + Surname

### Example
John Michael Smith

### Structure
[Given Name] [Middle Name(s)] [Surname]

### Common ER Challenges
- Middle names omitted
- Initials vs full names
- Nicknames
- Hyphenated surnames
- Name order inconsistencies

### Examples
- John Smith
- John M. Smith
- J. Smith
- Jonathan Smith

---

## 2. Spanish Compound Surnames

### Example
Gabriel García Márquez

### Structure
[Given Name] [Paternal Surname] [Maternal Surname]

### Common ER Challenges
- Maternal surname dropped
- Partial surname matching
- Inconsistent storage of surname fields
- Name order confusion

### Examples
- Gabriel García Márquez
- Gabriel García
- G. García Márquez

---

## 3. Arabic Name Chains

### Example
Mohammed bin Salman Al Saud

### Structure
[Given Name] [Patronymic] [Family Name]

### Common ER Challenges
- Multiple valid shortened forms
- Patronymics omitted
- Particles such as bin, ibn, bint, al
- Transliteration variation

### Examples
- Mohammed bin Salman
- Mohammed Al Saud
- M. bin Salman

---

## 4. East Asian Family Name First

### Example
Xi Jinping

### Structure
[Family Name] [Given Name]

### Common ER Challenges
- Family/given name reversal
- Romanization differences
- Token order changes during data entry

### Examples
- Xi Jinping
- Jinping Xi
- 習近平

---

## 5. Slavic Patronymics

### Example
Ivan Petrovich Sokolov

### Structure
[Given Name] [Patronymic] [Surname]

### Common ER Challenges
- Patronymic mistaken for middle name
- Patronymic omitted
- Transliteration inconsistencies
- Multiple abbreviated forms

### Examples
- Ivan Sokolov
- Ivan Petrovich Sokolov
- I. P. Sokolov

---

## 6. South Indian Initial-Based Names

### Example
R. Madhavan

### Structure
[Initial(s)] [Given Name]

### Common ER Challenges
- Initial expansion varies
- Family names omitted
- Reversal of name order
- Different representations of the same person

### Examples
- R Madhavan
- Ranganathan Madhavan
- Madhavan R

---

## 7. Names With Particles

### Examples
- Anna van der Berg
- Carlos de la Cruz
- Osama bin Laden

### Structure
[Given Name] [Particle] [Surname]

### Common ER Challenges
- Particles removed
- Particles merged into surnames
- Sorting inconsistencies
- Tokenization errors

### Examples
- van der Berg
- Vanderberg
- de la Cruz
- Delacruz

---

## 8. Hyphenated and Multi Word Surnames

### Example
Maria Lopez-Garcia

### Structure
[Given Name] [Compound Surname]

### Common ER Challenges
- Hyphen removal
- Incorrect token splitting
- Partial surname matching

### Examples
- Lopez-Garcia
- Lopez Garcia
- Garcia

---

## 9. Mononyms

### Example
Sukarno

### Structure
[Single Name]

### Common ER Challenges
- Systems requiring first and last names
- Duplicate detection
- Missing surname assumptions

### Examples
- Sukarno
- Madonna
- Pelé

---

## 10. Transliteration Variants

### Example
محمد

### Structure
Same underlying name represented differently across writing systems.

### Common ER Challenges
- Multiple romanization standards
- Script conversion inconsistencies
- Phonetic variation

### Examples
- Muhammad
- Mohammed
- Mohamad
- Mohammad

---

## 11. Chinese Romanization Variants

### Example
Zhang Wei

### Structure
Chinese names represented using different romanization systems.

### Common ER Challenges
- Wade-Giles vs Pinyin
- Family/given name order changes
- Spacing inconsistencies

### Examples
- Zhang Wei
- Chang Wei
- Wei Zhang

---

## 12. Nicknames and Diminutives

### Example
Robert Smith

### Structure
Formal names may appear as shortened variants.

### Common ER Challenges
- Nicknames are not string-similar
- Language-specific diminutives
- Informal vs legal records

### Examples
- Robert ↔ Bob
- William ↔ Bill

---

## Week 1 Notes

The first implementation target is script / Unicode-block detection, because it supports later handling for non-Latin names and transliteration-aware matching. Later weeks can turn these taxonomy families into rule dispatch groups for baseline comparison, convention-aware scoring, and explanations.
- Elizabeth ↔ Liz
- José ↔ Pepe

---

## Future Work

Potential normalization and matching enhancements:

1. Unicode script detection
2. Transliteration normalization
3. Particle-aware tokenization
4. Nickname resolution
5. Family-name-first detection
6. Patronymic identification
7. Name rarity weighting
8. Multi-script matching evaluation
9. Convention-aware matching rules
10. Convention-aware machine learning features

---

## References

- W3C Personal Names
- Unicode CLDR Person Names
- RapidFuzz
- Jellyfish
- Unidecode
- Splink
- Oracle Customer Screening Matching Guide
