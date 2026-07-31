"""Build the Week 2 convention-grouped synthetic name-pair dataset."""

from __future__ import annotations

import csv
from pathlib import Path


OUTPUT_PATH = Path("data/week2_name_pairs.csv")
FIELDNAMES = [
    "pair_id",
    "convention_family",
    "primary_name",
    "variant_name",
    "match_expected",
    "structural_note",
]


SEED_PAIRS = [
    ("western_given_surname", "John Michael Smith", "John M. Smith", True, "Middle name may appear as an initial."),
    ("western_given_surname", "John Smith", "Jane Smith", False, "Same surname but different given name."),
    ("western_given_surname", "William Johnson", "Bill Johnson", True, "Nickname may not be string-similar to formal given name."),
    ("western_given_surname", "Michael Brown", "Michael Green", False, "Same given name but different surname."),
    ("spanish_compound_surnames", "Gabriel Garcia Marquez", "Gabriel Garcia", True, "Maternal surname may be omitted in a shorter record."),
    ("spanish_compound_surnames", "Maria Fernanda Lopez Garcia", "Maria Lopez", True, "Compound surname may be partially recorded."),
    ("spanish_compound_surnames", "Carlos Ruiz Martinez", "Carlos Ruiz Hernandez", False, "Shared paternal surname but different maternal surname."),
    ("spanish_compound_surnames", "Ana Maria Torres Vega", "Ana Vega", False, "Possible overlap but not enough structure for baseline certainty."),
    ("arabic_patronymic_chain", "Mohammed bin Salman Al Saud", "Mohamed b. Salman", True, "Patronymic particle and transliteration may vary."),
    ("arabic_patronymic_chain", "Omar ibn Khalid", "Omar bin Khaled", True, "Patronymic particle and transliteration may vary."),
    ("arabic_patronymic_chain", "Mohammed bin Salman", "Omar bin Salman", False, "Shared patronymic chain but different given name."),
    ("arabic_patronymic_chain", "Fatima bint Ali", "Fatima bint Hassan", False, "Same given name and particle but different patronymic."),
    ("east_asian_family_first", "Xi Jinping", "Jinping Xi", True, "Family and given name order may be reversed in storage."),
    ("east_asian_family_first", "Zhang Wei", "Wei Zhang", True, "Family and given name order may be reversed in storage."),
    ("east_asian_family_first", "Li Na", "Li Wei", False, "Same family name but different given name."),
    ("east_asian_family_first", "Kim Min Jae", "Kim Min Su", False, "Shared family and first given syllable but different final syllable."),
    ("slavic_patronymic", "Ivan Petrovich Sokolov", "I. P. Sokolov", True, "Given name and patronymic may be abbreviated."),
    ("slavic_patronymic", "Natalia Ivanovna Petrova", "N. I. Petrova", True, "Given name and patronymic may be abbreviated."),
    ("slavic_patronymic", "Ivan Petrovich Sokolov", "Ivan Ivanovich Sokolov", False, "Same given and surname but different patronymic."),
    ("slavic_patronymic", "Olga Sergeevna Ivanova", "Olga Ivanova", True, "Patronymic may be omitted."),
    ("south_indian_initials", "R. Madhavan", "Ranganathan Madhavan", True, "Initial may represent an expanded family or place element."),
    ("south_indian_initials", "S. Raman", "Sundar Raman", True, "Initial may be expanded in another record."),
    ("south_indian_initials", "R. Madhavan", "S. Madhavan", False, "Same given name with different initial."),
    ("south_indian_initials", "Madhavan R", "Madhavan S", False, "Same given name with different trailing initial."),
    ("particles", "Anna van der Berg", "Anna Vanderberg", True, "Particles may be spaced, merged, or dropped."),
    ("particles", "Carlos de la Cruz", "Carlos Delacruz", True, "Particles may be spaced, merged, or dropped."),
    ("particles", "Anna van der Berg", "Anna van Dijk", False, "Same given name and particle with different surname."),
    ("particles", "Jean de Villiers", "Jean Villeneuve", False, "Similar-looking surname prefix but different surname."),
    ("hyphenated_multiword_surname", "Maria Lopez-Garcia", "Maria Lopez Garcia", True, "Hyphenated surnames may be split or normalized."),
    ("hyphenated_multiword_surname", "Anne Marie Smith-Jones", "Anne Smith Jones", True, "Compound names may be re-tokenized."),
    ("hyphenated_multiword_surname", "Maria Lopez-Garcia", "Maria Garcia", True, "Partial surname may be recorded."),
    ("hyphenated_multiword_surname", "Anne Smith-Jones", "Anne Smith", False, "Partial surname may be ambiguous for the baseline target."),
    ("mononym", "Sukarno", "Sukarno", True, "Single-token names should not require a missing surname."),
    ("mononym", "Madonna", "Madonna Ciccone", True, "Mononym may appear with a longer legal or stage-name form."),
    ("mononym", "Sukarno", "Suharto", False, "Similar single-token names are still different names."),
    ("mononym", "Prince", "Princess", False, "Similar strings are not the same name."),
    ("transliteration_variants", "Muhammad", "Mohammed", True, "Romanized forms can vary across transliteration systems."),
    ("transliteration_variants", "Yusuf", "Yousef", True, "Romanized forms can vary across transliteration systems."),
    ("transliteration_variants", "Khalid", "Khaled", True, "Romanized forms can vary across transliteration systems."),
    ("transliteration_variants", "Mohammed", "Mahmoud", False, "Similar spelling family but different name."),
    ("chinese_romanization", "Zhang Wei", "Chang Wei", True, "Romanization systems may produce different Latin spellings."),
    ("chinese_romanization", "Beijing Wang", "Pei-ching Wang", True, "Romanization systems may produce different Latin spellings."),
    ("chinese_romanization", "Zhang Wei", "Wang Wei", False, "Same given name but different family name."),
    ("chinese_romanization", "Chen Li", "Li Chen", True, "Order may be reversed in romanized records."),
    ("nicknames_diminutives", "Robert Smith", "Bob Smith", True, "Nicknames may not be string-similar to formal names."),
    ("nicknames_diminutives", "William Brown", "Bill Brown", True, "Nicknames may not be string-similar to formal names."),
    ("nicknames_diminutives", "Elizabeth Jones", "Liz Jones", True, "Nicknames may not be string-similar to formal names."),
    ("nicknames_diminutives", "Robert Smith", "Roberta Smith", False, "Similar string but different given name."),
]


FAMILY_EXTRAS = {
    "western_given_surname": [
        ("John Michael Smith", "J. M. Smith", True),
        ("Sarah Anne Miller", "Sarah A Miller", True),
        ("David Lee Wilson", "David Wilson", True),
        ("James Robert Taylor", "James Taylor", True),
        ("Emily Rose Davis", "Emily R. Davis", True),
        ("Thomas Alan Moore", "Tom Moore", True),
        ("Daniel Joseph White", "Dan White", True),
        ("Rebecca Lynn Hall", "Becca Hall", True),
        ("Peter Collins", "Paula Collins", False),
        ("Kevin Walsh", "Kevin Hayes", False),
        ("Sarah Miller", "Sarah Wilson", False),
        ("David Taylor", "Daniel Taylor", False),
        ("Emily Davis", "Emma Davis", False),
        ("Thomas Moore", "Thomas Morris", False),
        ("Rebecca Hall", "Rachel Hall", False),
        ("James Taylor", "James Tyler", False),
    ],
    "spanish_compound_surnames": [
        ("Luis Alberto Perez Gomez", "Luis Perez", True),
        ("Sofia Martinez Lopez", "Sofia Martinez", True),
        ("Diego Herrera Ruiz", "Diego Herrera", True),
        ("Lucia Moreno Castro", "Lucia M. Castro", True),
        ("Rafael Ortega Diaz", "Rafael Ortega", True),
        ("Isabel Torres Vega", "Isabel Torres", True),
        ("Mateo Cruz Santos", "Mateo Cruz", True),
        ("Elena Ruiz Ortega", "Elena Ortega", False),
        ("Pablo Sanchez Rivera", "Pablo Sanchez Morales", False),
        ("Lucia Fernandez Cruz", "Lucia Cruz", False),
        ("Luis Perez Gomez", "Luis Perez Rios", False),
        ("Sofia Martinez Lopez", "Sofia Martin Lopez", False),
        ("Diego Herrera Ruiz", "Diego Herrera Soto", False),
        ("Lucia Moreno Castro", "Lucia Castro Moreno", True),
        ("Rafael Ortega Diaz", "Rafael Diaz Ortega", True),
        ("Mateo Cruz Santos", "Mateo Santos Cruz", True),
    ],
    "arabic_patronymic_chain": [
        ("Mohammed Al Hassan", "Muhammad al-Hasan", True),
        ("Abdullah ibn Omar", "Abdallah bin Umar", True),
        ("Aisha bint Khalid", "Aisha bt Khaled", True),
        ("Yousef al Nasser", "Yusuf Alnasser", True),
        ("Hassan ibn Ali", "Hasan bin Ali", True),
        ("Layla bint Ahmed", "Laila bt Ahmad", True),
        ("Salman al Farisi", "Salman Alfarisi", True),
        ("Omar bin Said", "Ali bin Said", False),
        ("Maryam bint Yusuf", "Maryam bint Idris", False),
        ("Yusuf bin Hassan", "Tariq bin Hassan", False),
        ("Aisha bint Khalid", "Aisha bint Hamid", False),
        ("Yousef al Nasser", "Yousef al Mansour", False),
        ("Hassan ibn Ali", "Hussein ibn Ali", False),
        ("Layla bint Ahmed", "Maya bint Ahmed", False),
        ("Salman al Farisi", "Salman al Qureshi", False),
        ("Abdullah ibn Omar", "Abdullah ibn Khalid", False),
    ],
    "east_asian_family_first": [
        ("Wang Fang", "Fang Wang", True),
        ("Liu Yang", "Yang Liu", True),
        ("Park Ji Min", "Ji Min Park", True),
        ("Chen Li", "Li Chen", True),
        ("Zhao Ming", "Ming Zhao", True),
        ("Kim Min Jae", "Min Jae Kim", True),
        ("Tanaka Hiroshi", "Hiroshi Tanaka", True),
        ("Zhao Lei", "Zhao Yun", False),
        ("Lee Min Ho", "Lee Min Jae", False),
        ("Wang Fang", "Wang Fei", False),
        ("Liu Yang", "Liu Yong", False),
        ("Park Ji Min", "Park Ji Su", False),
        ("Chen Li", "Zhang Li", False),
        ("Zhao Ming", "Zhao Min", False),
        ("Park Seo Joon", "Park Seo Yeon", False),
        ("Tanaka Hiroshi", "Tanaka Haruto", False),
    ],
    "slavic_patronymic": [
        ("Sergei Ivanovich Petrov", "S. I. Petrov", True),
        ("Dmitri Alexeevich Volkov", "Dmitri Volkov", True),
        ("Maria Sergeevna Smirnova", "M. S. Smirnova", True),
        ("Tatiana Borisovna Orlova", "Tatiana Orlova", True),
        ("Pavel Nikolaevich Morozov", "P. N. Morozov", True),
        ("Irina Viktorovna Sokolova", "Irina Sokolova", True),
        ("Andrei Mikhailovich Kuznetsov", "A. M. Kuznetsov", True),
        ("Anna Ivanovna Kuznetsova", "Anna Petrovna Kuznetsova", False),
        ("Yuri Andreevich Volkov", "Yuri Pavlovich Volkov", False),
        ("Sergei Ivanovich Petrov", "Sergei Petrovich Petrov", False),
        ("Dmitri Alexeevich Volkov", "Dmitri Alexeevich Orlov", False),
        ("Maria Sergeevna Smirnova", "Marina Sergeevna Smirnova", False),
        ("Olga Sergeevna Ivanova", "Olga Nikolaevna Ivanova", False),
        ("Pavel Nikolaevich Morozov", "Pavel Nikolaevich Mikhailov", False),
        ("Irina Viktorovna Sokolova", "Irina Viktorovna Popova", False),
        ("Andrei Mikhailovich Kuznetsov", "Andrei Sergeevich Kuznetsov", False),
    ],
    "south_indian_initials": [
        ("K. Balachander", "Kailasam Balachander", True),
        ("M. S. Subbulakshmi", "Madurai Shanmukhavadivu Subbulakshmi", True),
        ("A. R. Rahman", "Allah Rakha Rahman", True),
        ("N. Krishnan", "Narayanan Krishnan", True),
        ("K. Venkatesh", "Krishnan Venkatesh", True),
        ("P. V. Sindhu", "Pusarla Venkata Sindhu", True),
        ("C. V. Raman", "Chandrasekhara Venkata Raman", True),
        ("R. Kumar", "S. Kumar", False),
        ("Suresh K", "Suresh M", False),
        ("S. Raman", "K. Raman", False),
        ("A. R. Rahman", "A. K. Rahman", False),
        ("P. V. Sindhu", "S. V. Sindhu", False),
        ("C. V. Raman", "C. S. Raman", False),
        ("K. Balachander", "R. Balachander", False),
        ("M. S. Subbulakshmi", "M. R. Subbulakshmi", False),
        ("R. Madhavan", "R. Mohan", False),
    ],
    "particles": [
        ("Ludwig van Beethoven", "Ludwig Vanbeethoven", True),
        ("Miguel de Cervantes", "Miguel Cervantes", True),
        ("Leonardo da Vinci", "Leonardo Davinci", True),
        ("Felipe de los Santos", "Felipe Delossantos", True),
        ("Hans van Dam", "Hans Vandam", True),
        ("Jean de Villiers", "Jean DeVilliers", True),
        ("Maria del Carmen", "Maria Delcarmen", True),
        ("Marco de Luca", "Marco de Marco", False),
        ("Hans van Dam", "Hans van Loon", False),
        ("Marie de Beauvoir", "Marie Villeneuve", False),
        ("Miguel de Cervantes", "Miguel de la Cruz", False),
        ("Leonardo da Vinci", "Leonardo de Luca", False),
        ("Carlos de la Cruz", "Carlos de Leon", False),
        ("Maria del Carmen", "Maria del Rio", False),
        ("Ludwig van Beethoven", "Ludwig van Buren", False),
        ("Anna van Dijk", "Anna van Dyke", True),
    ],
    "hyphenated_multiword_surname": [
        ("Jean Paul Sartre-Beauvoir", "Jean Paul Sartre Beauvoir", True),
        ("Helena Bonham Carter", "Helena Bonham-Carter", True),
        ("Mary Kate Olsen", "Mary-Kate Olsen", True),
        ("Lena Marie Cole-Baker", "Lena Marie Cole Baker", True),
        ("Sara Jacobs-Wright", "Sara Jacobs Wright", True),
        ("Nora Al-Khatib", "Nora Al Khatib", True),
        ("Emma Johnson Lee", "Emma Johnson-Lee", True),
        ("Jean Luc Picard", "Jean-Luc Martin", False),
        ("Lena Cole-Baker", "Lena Cole", False),
        ("Ella Hart-Bennett", "Ella Bennett", True),
        ("Helena Bonham Carter", "Helena Carter", False),
        ("Mary Kate Olsen", "Mary-Kate Olson", False),
        ("Nora Al-Khatib", "Nora Al-Hakim", False),
        ("Emma Johnson Lee", "Emma Johnson", False),
        ("Jean Paul Sartre-Beauvoir", "Jean Paul Beauvoir", False),
        ("Anne Marie Smith-Jones", "Anne Marie Jones", False),
    ],
    "mononym": [
        ("Cher", "Cherilyn Sarkisian", True),
        ("Bono", "Paul Hewson", True),
        ("Rihanna", "Robyn Rihanna Fenty", True),
        ("Sting", "Gordon Sumner", True),
        ("Voltaire", "Voltaire", True),
        ("Pele", "Pele", True),
        ("Zendaya", "Zendaya Coleman", True),
        ("Pele", "Edson Arantes do Nascimento", False),
        ("Sting", "Steven Tyler", False),
        ("Plato", "Socrates", False),
        ("Slash", "Stash", False),
        ("Cher", "Cheryl", False),
        ("Bono", "Bruno", False),
        ("Madonna", "Maradona", False),
        ("Zendaya", "Zenaida", False),
        ("Pele", "Pelle", False),
    ],
    "transliteration_variants": [
        ("Hussein", "Husayn", True),
        ("Aaliyah", "Aliya", True),
        ("Tariq", "Tarek", True),
        ("Bilal", "Belal", True),
        ("Ibrahim", "Ibraheem", True),
        ("Hamza", "Hamzah", True),
        ("Mariam", "Maryam", True),
        ("Karim", "Kamal", False),
        ("Idris", "Anas", False),
        ("Hussein", "Hassan", False),
        ("Aaliyah", "Amira", False),
        ("Tariq", "Farid", False),
        ("Khalid", "Walid", False),
        ("Yusuf", "Yasin", False),
        ("Mariam", "Mariam", True),
        ("Nasser", "Nasir", True),
    ],
    "chinese_romanization": [
        ("Chou Yun Fat", "Zhou Runfa", True),
        ("Mao Tse Tung", "Mao Zedong", True),
        ("Peking Li", "Beijing Li", True),
        ("Liang Chaowei", "Leung Chiu Wai", True),
        ("Huang Bo", "Bo Huang", True),
        ("Wade Chen", "Wei Chen", False),
        ("Hsiao Ming", "Xiao Ming", True),
        ("Chang Li", "Wang Li", False),
        ("Sun Li", "Sun Na", False),
        ("Chen Li", "Chen Wei", False),
        ("Mao Zedong", "Mao Zemin", False),
        ("Peking Li", "Beijing Wang", False),
        ("Chou Yun Fat", "Chow Yun Fat", True),
        ("Tsai Ing Wen", "Cai Yingwen", True),
        ("Hsiao Ming", "Huang Ming", False),
        ("Zhou Runfa", "Zhou Rongfa", True),
    ],
    "nicknames_diminutives": [
        ("Margaret Clark", "Maggie Clark", True),
        ("Richard Davis", "Dick Davis", True),
        ("Katherine Evans", "Kate Evans", True),
        ("Joseph Carter", "Joey Carter", True),
        ("Theodore Walsh", "Ted Walsh", True),
        ("Charlotte Reed", "Lottie Reed", True),
        ("Edward Wilson", "Ed Wilson", True),
        ("Robert Clark", "Rachel Clark", False),
        ("Daniel Hayes", "Danielle Hayes", False),
        ("William Brown", "Willow Brown", False),
        ("Elizabeth Jones", "Eliza James", False),
        ("Katherine Evans", "Kathleen Evans", False),
        ("Richard Davis", "Rachel Davis", False),
        ("Margaret Clark", "Morgan Clark", False),
        ("Edward Wilson", "Edwin Wilson", False),
        ("Thomas Hall", "Tom Hall", True),
    ],
}


def _row(
    convention_family: str,
    primary_name: str,
    variant_name: str,
    match_expected: bool,
    structural_note: str,
) -> dict[str, str]:
    return {
        "pair_id": "",
        "convention_family": convention_family,
        "primary_name": primary_name,
        "variant_name": variant_name,
        "match_expected": str(match_expected).lower(),
        "structural_note": structural_note,
    }


def build_rows(target_size: int = 240) -> list[dict[str, str]]:
    """Build a deterministic synthetic dataset with at least target_size rows."""
    rows = [_row(*pair) for pair in SEED_PAIRS]
    for family, pairs in FAMILY_EXTRAS.items():
        for primary, variant, expected in pairs:
            rows.append(_row(family, primary, variant, expected, f"Synthetic {family} test case."))

    rows = rows[:target_size]
    for index, row in enumerate(rows, start=1):
        row["pair_id"] = f"w2-{index:03d}"
    return rows


def write_rows(path: Path = OUTPUT_PATH) -> None:
    rows = build_rows()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    write_rows()
    print(f"Wrote {len(build_rows())} rows to {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
