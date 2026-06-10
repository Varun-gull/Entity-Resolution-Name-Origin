# Week 1 Library And Reference Survey

## Purpose

This survey records the starting references and open-source tools for the name-origin intelligence project. The focus is convention-aware entity resolution: how names are structured, stored, normalized, tokenized, romanized, and compared. The project does not infer race, ethnicity, nationality, identity, or birthplace.

## References

### W3C: Personal Names Around The World

URL: https://www.w3.org/International/questions/qa-personal-names

Use: conceptual reference for why name software should not assume a universal first-name / last-name model. It motivates the taxonomy categories around field order, number of name parts, mononyms, particles, and local formatting assumptions.

### Unicode CLDR Person Names

URL: https://cldr.unicode.org/translation/person-names

Use: reference for locale-aware name formatting fields and ordering conventions. CLDR is useful for understanding how software can represent name fields without forcing every locale into one storage/display model.

### Unicode UTS #35, Person Names

URL: https://unicode.org/reports/tr35/tr35-personNames.html

Use: formal technical reference for person-name field structure, formatting, and locale-specific display behavior. This is a good source for later rule design around given/family order and particles.

### Falsehoods Programmers Believe About Names

URL: https://www.kalzumeus.com/2010/06/17/falsehoods-programmers-believe-about-names/

Use: cautionary reference for assumptions to avoid. It supports the project framing that names are messy data, not a reliable proxy for identity or demographic inference.

## Libraries

### RapidFuzz

URL: https://github.com/rapidfuzz/RapidFuzz

Role: fast string similarity library for the origin-blind baseline. Useful scorers include ratio, partial ratio, token sort ratio, and token set ratio.

Strengths:
- Fast fuzzy matching.
- Good baseline for edit-distance and token-overlap comparisons.
- Easy to evaluate across synthetic name pairs.

Limitations:
- Does not know which tokens are given names, surnames, particles, patronymics, or initials.
- Can penalize culturally normal reordering or omission patterns unless rules are added around it.

### Jellyfish

URL: https://github.com/jamesturk/jellyfish

Role: phonetic encoders and edit-distance metrics for the baseline. Useful methods include Soundex, Metaphone, NYSIIS, Jaro, and Jaro-Winkler.

Strengths:
- Adds phonetic and distance-based comparison beyond exact text.
- Helpful for westernized spellings and small spelling variations.

Limitations:
- Many phonetic encoders are English-centric.
- Not enough by itself for cross-script names, transliteration variants, or convention-specific token roles.

### Unidecode

URL: https://github.com/avian2/unidecode

Role: ASCII transliteration / folding utility for baseline normalization.

Strengths:
- Quickly converts many accented or non-ASCII characters into ASCII approximations.
- Useful for coarse normalization before string comparison.

Limitations:
- Transliteration is approximate and can lose information.
- Should not be treated as a person-identity signal; it is only a text normalization step.

### nameparser

URL: https://github.com/derek73/python-nameparser

Role: simple parsing of full names into title, first, middle, last, and suffix fields.

Strengths:
- Convenient baseline parser for common western-style names.
- Useful as a comparison point for why convention-aware rules are needed.

Limitations:
- Not designed to fully represent global naming conventions.
- Can misclassify particles, patronymics, mononyms, initials, and family-name-first structures.

### regex

URL: https://github.com/mrabarnett/mrab-regex

Role: Unicode-aware regular expressions for script detection and tokenization.

Strengths:
- Better Unicode support than basic regular expressions.
- Useful for script-aware preprocessing and token rules.

Limitations:
- Pattern matching alone does not solve entity resolution.
- Rules must still be tied to evaluated matching behavior.

## Week 1 Takeaway

The baseline should start with RapidFuzz and Jellyfish because they are easy to score and explain. The convention-aware system should add preprocessing and rule dispatch around script detection, token roles, particles, patronymics, name order, and transliteration variants.
