"""Build an independent holdout dataset for matcher evaluation.

The holdout file intentionally uses fresh name pairs instead of expanding the
Week 2/Week 6 seed pairs with punctuation variants. It keeps the same CSV
schema so the existing evaluators can score it directly.
"""

from __future__ import annotations

import csv
from pathlib import Path

from src.name_origin.build_week2_pairs import FIELDNAMES, _row


OUTPUT_PATH = Path("data/holdout_name_pairs.csv")
ROWS_PER_FAMILY = 100
MATCHES_PER_FAMILY = ROWS_PER_FAMILY // 2


GIVEN = [
    "Adrian",
    "Bianca",
    "Caleb",
    "Diana",
    "Elias",
    "Farah",
    "Gavin",
    "Helena",
    "Iris",
    "Julian",
    "Keira",
    "Leon",
    "Maya",
    "Nolan",
    "Olivia",
    "Priya",
    "Quinn",
    "Rafael",
    "Selena",
    "Tobias",
    "Uma",
    "Victor",
    "Willa",
    "Xavier",
    "Yara",
    "Zane",
    "Amara",
    "Bruno",
    "Celine",
    "Dario",
    "Elena",
    "Felix",
    "Gia",
    "Hugo",
    "Ines",
    "Jonas",
    "Kara",
    "Luca",
    "Mina",
    "Noah",
    "Omar",
    "Petra",
    "Rina",
    "Soren",
    "Talia",
    "Uri",
    "Vera",
    "Wesley",
    "Xena",
    "Yusuf",
    "Zara",
    "Anika",
    "Boris",
    "Clara",
    "Dmitri",
    "Esme",
    "Fiona",
    "Greta",
    "Hamid",
    "Ilya",
    "Jamil",
]
SURNAMES = [
    "Alden",
    "Bennett",
    "Caldwell",
    "Donovan",
    "Ellis",
    "Foster",
    "Granger",
    "Hale",
    "Iverson",
    "Keller",
    "Larkin",
    "Mercer",
    "Norris",
    "Osborne",
    "Porter",
    "Quincy",
    "Roswell",
    "Sterling",
    "Talbot",
    "Underwood",
    "Voss",
    "Whitaker",
    "York",
    "Zimmer",
    "Archer",
    "Baxter",
    "Carver",
    "Dalton",
    "Emerson",
    "Finley",
    "Garrison",
    "Huxley",
    "Irving",
    "Jacobs",
    "Kendall",
    "Langford",
    "Marlow",
    "Norwood",
    "Oakley",
    "Prescott",
    "Ridley",
    "Sawyer",
    "Thorne",
    "Vaughn",
    "Winslow",
    "Yates",
    "Zeller",
    "Briar",
    "Crosby",
    "Dunbar",
    "Everett",
    "Fairfax",
    "Gable",
]
SPANISH_GIVEN = [
    "Alonso",
    "Beatriz",
    "Camila",
    "Diego",
    "Esteban",
    "Florencia",
    "Guillermo",
    "Hector",
    "Ines",
    "Julieta",
    "Leandro",
    "Marisol",
    "Nicolas",
    "Paloma",
    "Raquel",
    "Santiago",
    "Teresa",
    "Valeria",
    "Ximena",
    "Yolanda",
]
SPANISH_SURNAMES = [
    "Alvarez",
    "Benitez",
    "Castillo",
    "Dominguez",
    "Escobar",
    "Fuentes",
    "Galindo",
    "Herrera",
    "Ibarra",
    "Jimenez",
    "Ledesma",
    "Mendoza",
    "Navarro",
    "Ortega",
    "Paredes",
    "Quiroga",
    "Ramirez",
    "Salcedo",
    "Toledo",
    "Valdez",
    "Zamora",
    "Cabrera",
    "Montoya",
    "Vargas",
]
ARABIC_GIVEN = [
    "Adel",
    "Basma",
    "Dalia",
    "Emir",
    "Fadi",
    "Hana",
    "Jamal",
    "Karim",
    "Lina",
    "Mazen",
    "Nadia",
    "Rami",
    "Samir",
    "Tariq",
    "Zain",
    "Amira",
    "Bilal",
    "Farid",
    "Leila",
    "Noura",
]
ARABIC_TAILS = [
    "Haddad",
    "Masri",
    "Qasim",
    "Rahman",
    "Sabbagh",
    "Tamimi",
    "Yassin",
    "Zahran",
    "Khatib",
    "Nasser",
    "Mansour",
    "Sharif",
    "Khalil",
    "Fahmi",
    "Rashid",
    "Salem",
]
EAST_ASIAN_FAMILIES = [
    "Aoki",
    "Choi",
    "Fujita",
    "Guo",
    "Han",
    "Ishikawa",
    "Jung",
    "Kobayashi",
    "Luo",
    "Mori",
    "Nakamura",
    "Oh",
    "Qiao",
    "Shen",
    "Tsai",
    "Ueda",
    "Wu",
    "Xu",
    "Yamamoto",
    "Zhu",
]
EAST_ASIAN_GIVEN = [
    "Akira",
    "Bo",
    "Chao",
    "Daichi",
    "Eun",
    "Fang",
    "Haru",
    "Jae",
    "Kai",
    "Ling",
    "Min",
    "Nari",
    "Ren",
    "Sora",
    "Tao",
    "Yuna",
    "Zhi",
    "Hiro",
    "Mei",
    "Riku",
]
SLAVIC_GIVEN = [
    "Anton",
    "Boris",
    "Daria",
    "Egor",
    "Galina",
    "Irina",
    "Kirill",
    "Larisa",
    "Mikhail",
    "Nina",
    "Oleg",
    "Polina",
    "Roman",
    "Svetlana",
    "Viktor",
    "Yelena",
]
SLAVIC_PATRONYMICS = [
    "Antonovich",
    "Borisovich",
    "Dmitrievich",
    "Egorovich",
    "Ivanovich",
    "Kirillovich",
    "Mikhailovich",
    "Nikolaevich",
    "Pavlovich",
    "Romanovich",
    "Sergeevich",
    "Viktorovich",
    "Alexandrovna",
    "Borisovna",
    "Dmitrievna",
    "Ivanovna",
]
SLAVIC_SURNAMES = [
    "Akimov",
    "Belov",
    "Chernov",
    "Danilov",
    "Egorov",
    "Fedorov",
    "Gromov",
    "Karpov",
    "Lebedev",
    "Makarov",
    "Novikov",
    "Orlov",
    "Pavlov",
    "Rudenko",
    "Sorokin",
    "Titov",
]
SOUTH_INDIAN_EXPANSIONS = [
    "Ananth",
    "Balakrishnan",
    "Chandrasekar",
    "Damodaran",
    "Eswaran",
    "Ganapathy",
    "Harikrishnan",
    "Jayaraman",
    "Karthikeyan",
    "Lakshminarayanan",
    "Murugesan",
    "Narayanan",
    "Padmanabhan",
    "Raghavan",
    "Subramanian",
    "Venkataraman",
]
SOUTH_INDIAN_FINALS = [
    "Anand",
    "Balan",
    "Chitra",
    "Devan",
    "Ganesh",
    "Hari",
    "Kannan",
    "Lakshmi",
    "Mohan",
    "Natarajan",
    "Prakash",
    "Rajan",
    "Sridhar",
    "Vijay",
    "Yamini",
    "Gopal",
]
PARTICLES = ["al", "da", "de", "del", "der", "di", "du", "la", "van", "von"]
PARTICLE_SURNAMES = [
    "Aurel",
    "Bastien",
    "Cortez",
    "Dumont",
    "Estevez",
    "Falken",
    "Grimaldi",
    "Hagen",
    "Isola",
    "Jardin",
    "Keller",
    "Loren",
    "Moreau",
    "Neri",
    "Orsini",
    "Pereira",
]
MONONYMS = [
    "Adele",
    "Bjork",
    "Enya",
    "Hokusai",
    "Kesha",
    "Lorde",
    "Moliere",
    "Neymar",
    "Pelé",
    "Sappho",
    "Selassie",
    "Sting",
    "Teller",
    "Usher",
    "Zendaya",
    "Banksy",
    "Drake",
    "Halsey",
    "Kareem",
    "Lizzo",
]
MONONYM_NEGATIVES = [
    "Adelle",
    "Bjorn",
    "Ennio",
    "Hiroshi",
    "Keisha",
    "Lorna",
    "Marlene",
    "Nelson",
    "Peleus",
    "Sapphira",
    "Selene",
    "Sterling",
    "Taylor",
    "Ursula",
    "Zinnia",
    "Benson",
    "Darian",
    "Hadley",
    "Kieran",
    "Lina",
    "Arielle",
    "Bastian",
    "Cassia",
    "Dorian",
    "Elodie",
    "Fabian",
    "Giselle",
    "Harper",
    "Isolde",
    "Jovian",
    "Kaelin",
    "Lucien",
    "Maribel",
    "Nadine",
    "Oriana",
    "Pascal",
    "Quintin",
    "Rosina",
    "Sabine",
    "Tavian",
    "Ulric",
    "Viviana",
    "Winston",
    "Xavion",
    "Yvette",
    "Zorian",
    "Alaric",
    "Briony",
    "Corwin",
    "Delphine",
]
NICKNAMES = [
    ("William", "Bill"),
    ("Robert", "Bob"),
    ("Rebecca", "Becca"),
    ("Daniel", "Dan"),
    ("Richard", "Dick"),
    ("Edward", "Ed"),
    ("Katherine", "Kate"),
    ("Elizabeth", "Liz"),
    ("Margaret", "Maggie"),
    ("Joseph", "Joey"),
    ("Theodore", "Ted"),
    ("Thomas", "Tom"),
]
CYRILLIC_TRUE = [
    ("Andrei Rublev", "Андрей Рублёв"),
    ("Boris Pasternak", "Борис Пастернак"),
    ("Daria Kasatkina", "Дарья Касаткина"),
    ("Mikhail Bulgakov", "Михаил Булгаков"),
    ("Nina Berberova", "Нина Берберова"),
    ("Oleg Menshikov", "Олег Меньшиков"),
    ("Polina Gagarina", "Полина Гагарина"),
    ("Roman Abramovich", "Роман Абрамович"),
]
CYRILLIC_FALSE = [
    ("Andrei Rublev", "Борис Пастернак"),
    ("Daria Kasatkina", "Нина Берберова"),
    ("Mikhail Bulgakov", "Олег Меньшиков"),
    ("Roman Abramovich", "Полина Гагарина"),
    ("Nina Berberova", "Андрей Рублёв"),
    ("Oleg Menshikov", "Михаил Булгаков"),
    ("Boris Pasternak", "Роман Абрамович"),
    ("Polina Gagarina", "Дарья Касаткина"),
]
TRANSLITERATION_SPELLINGS = [
    ("Amina", "Ameena"),
    ("Kareem", "Karim"),
    ("Sofia", "Sofiya"),
    ("Sergey", "Sergei"),
    ("Dmitriy", "Dmitri"),
    ("Yakov", "Iakov"),
    ("Maksim", "Maxim"),
    ("Aleksandr", "Alexander"),
    ("Nikolay", "Nikolai"),
    ("Fedor", "Fyodor"),
]
ROMANIZATION_TRUE = [
    ("Zhang", "Chang"),
    ("Zhou", "Chou"),
    ("Zhou", "Chow"),
    ("Hsiao", "Xiao"),
]
CHINESE_FAMILIES = ["Zhang", "Zhou", "Chou", "Hsiao", "Chang", "Liang", "Tang", "Song", "Huang", "Deng"]
CHINESE_GIVEN = ["An", "Bao", "Chen", "De", "Feng", "Guang", "Hao", "Jia", "Kun", "Lan", "Ming", "Qiang"]


def _initial(name: str) -> str:
    return f"{name[0]}."


def _pair_id(family: str, offset: int) -> str:
    return f"ho-{family}-{offset + 1:03d}"


def _add(rows: list[dict[str, str]], family: str, primary: str, variant: str, expected: bool, note: str) -> None:
    row = _row(family, primary, variant, expected, note)
    row["pair_id"] = _pair_id(family, len(rows))
    rows.append(row)


def build_western() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(25):
        formal, nickname = NICKNAMES[i % len(NICKNAMES)]
        surname = SURNAMES[i]
        _add(rows, "western_given_surname", f"{formal} {surname}", f"{nickname} {surname}", True, "Fresh holdout nickname variant with same surname.")
    for i in range(25):
        given = GIVEN[i]
        middle = GIVEN[i + 20]
        surname = SURNAMES[i + 25]
        _add(rows, "western_given_surname", f"{given} {middle} {surname}", f"{given} {_initial(middle)} {surname}", True, "Fresh holdout middle-name initial variant.")
    for i in range(25):
        surname = SURNAMES[i]
        _add(rows, "western_given_surname", f"{GIVEN[i]} {surname}", f"{GIVEN[i + 1]} {surname}", False, "Fresh holdout shared surname with different given name.")
    for i in range(25):
        given = GIVEN[i + 25]
        _add(rows, "western_given_surname", f"{given} {SURNAMES[i]}", f"{given} {SURNAMES[i + 1]}", False, "Fresh holdout same given name with different surname.")
    return rows


def build_spanish() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(25):
        given = SPANISH_GIVEN[i % len(SPANISH_GIVEN)]
        paternal = SPANISH_SURNAMES[i % len(SPANISH_SURNAMES)]
        maternal = SPANISH_SURNAMES[(i + 7) % len(SPANISH_SURNAMES)]
        _add(rows, "spanish_compound_surnames", f"{given} {paternal} {maternal}", f"{given} {paternal}", True, "Fresh holdout maternal surname omission.")
    for i in range(25):
        given = SPANISH_GIVEN[(i + 3) % len(SPANISH_GIVEN)]
        paternal = SPANISH_SURNAMES[(i + 4) % len(SPANISH_SURNAMES)]
        maternal = SPANISH_SURNAMES[(i + 11) % len(SPANISH_SURNAMES)]
        _add(rows, "spanish_compound_surnames", f"{given} {paternal} {maternal}", f"{given} {_initial(paternal)} {maternal}", True, "Fresh holdout paternal surname initial inside compound surname.")
    for i in range(25):
        given = SPANISH_GIVEN[i % len(SPANISH_GIVEN)]
        paternal = SPANISH_SURNAMES[i % len(SPANISH_SURNAMES)]
        maternal = SPANISH_SURNAMES[(i + 7) % len(SPANISH_SURNAMES)]
        other = SPANISH_SURNAMES[(i + 13) % len(SPANISH_SURNAMES)]
        _add(rows, "spanish_compound_surnames", f"{given} {paternal} {maternal}", f"{given} {paternal} {other}", False, "Fresh holdout shared paternal surname with different maternal surname.")
    for i in range(25):
        given = SPANISH_GIVEN[(i + 5) % len(SPANISH_GIVEN)]
        paternal = SPANISH_SURNAMES[(i + 2) % len(SPANISH_SURNAMES)]
        maternal = SPANISH_SURNAMES[(i + 9) % len(SPANISH_SURNAMES)]
        _add(rows, "spanish_compound_surnames", f"{given} {paternal} {maternal}", f"{SPANISH_GIVEN[(i + 6) % len(SPANISH_GIVEN)]} {paternal} {maternal}", False, "Fresh holdout same compound surname with different given name.")
    return rows


def build_arabic() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(17):
        given = ARABIC_GIVEN[i % len(ARABIC_GIVEN)]
        tail = ARABIC_TAILS[i % len(ARABIC_TAILS)]
        _add(rows, "arabic_patronymic_chain", f"{given} ibn {tail}", f"{given} bin {tail}", True, "Fresh holdout ibn/bin patronymic marker variant.")
    for i in range(17):
        given = ARABIC_GIVEN[(i + 3) % len(ARABIC_GIVEN)]
        tail = ARABIC_TAILS[(i + 5) % len(ARABIC_TAILS)]
        _add(rows, "arabic_patronymic_chain", f"{given} bint {tail}", f"{given} bt {tail}", True, "Fresh holdout bint/bt patronymic marker abbreviation.")
    for i in range(16):
        given = ARABIC_GIVEN[(i + 6) % len(ARABIC_GIVEN)]
        tail = ARABIC_TAILS[(i + 8) % len(ARABIC_TAILS)]
        _add(rows, "arabic_patronymic_chain", f"{given} al {tail}", f"{given} Al{tail}", True, "Fresh holdout al particle spacing variant.")
    for i in range(25):
        tail = ARABIC_TAILS[i % len(ARABIC_TAILS)]
        _add(rows, "arabic_patronymic_chain", f"{ARABIC_GIVEN[i % len(ARABIC_GIVEN)]} ibn {tail}", f"{ARABIC_GIVEN[(i + 1) % len(ARABIC_GIVEN)]} ibn {tail}", False, "Fresh holdout shared patronymic chain with different given name.")
    for i in range(25):
        given = ARABIC_GIVEN[(i + 4) % len(ARABIC_GIVEN)]
        _add(rows, "arabic_patronymic_chain", f"{given} bint {ARABIC_TAILS[i % len(ARABIC_TAILS)]}", f"{given} bint {ARABIC_TAILS[(i + 3) % len(ARABIC_TAILS)]}", False, "Fresh holdout same given name and marker with different patronymic tail.")
    return rows


def build_east_asian() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(50):
        family = EAST_ASIAN_FAMILIES[i % len(EAST_ASIAN_FAMILIES)]
        given = EAST_ASIAN_GIVEN[i % len(EAST_ASIAN_GIVEN)]
        second = EAST_ASIAN_GIVEN[(i + 5 + i // len(EAST_ASIAN_GIVEN)) % len(EAST_ASIAN_GIVEN)]
        given_name = f"{given} {second}"
        _add(rows, "east_asian_family_first", f"{family} {given_name}", f"{given_name} {family}", True, "Fresh holdout family-name-first order reversal.")
    for i in range(50):
        family = EAST_ASIAN_FAMILIES[i % len(EAST_ASIAN_FAMILIES)]
        given = EAST_ASIAN_GIVEN[i % len(EAST_ASIAN_GIVEN)]
        other = EAST_ASIAN_GIVEN[(i + 2 + i // len(EAST_ASIAN_GIVEN)) % len(EAST_ASIAN_GIVEN)]
        _add(rows, "east_asian_family_first", f"{family} {given}", f"{family} {other}", False, "Fresh holdout shared family name with different given name.")
    return rows


def build_slavic() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(25):
        given = SLAVIC_GIVEN[i % len(SLAVIC_GIVEN)]
        patronymic = SLAVIC_PATRONYMICS[i % len(SLAVIC_PATRONYMICS)]
        surname = SLAVIC_SURNAMES[(i + i // len(SLAVIC_SURNAMES)) % len(SLAVIC_SURNAMES)]
        _add(rows, "slavic_patronymic", f"{given} {patronymic} {surname}", f"{_initial(given)} {_initial(patronymic)} {surname}", True, "Fresh holdout given and patronymic initials.")
    for i in range(25):
        given = SLAVIC_GIVEN[(i + 4) % len(SLAVIC_GIVEN)]
        patronymic = SLAVIC_PATRONYMICS[(i + 5) % len(SLAVIC_PATRONYMICS)]
        surname = SLAVIC_SURNAMES[(i + 6 + i // len(SLAVIC_SURNAMES)) % len(SLAVIC_SURNAMES)]
        _add(rows, "slavic_patronymic", f"{given} {patronymic} {surname}", f"{given} {surname}", True, "Fresh holdout omitted patronymic.")
    for i in range(25):
        given = SLAVIC_GIVEN[i % len(SLAVIC_GIVEN)]
        surname = SLAVIC_SURNAMES[(i + i // len(SLAVIC_SURNAMES)) % len(SLAVIC_SURNAMES)]
        _add(rows, "slavic_patronymic", f"{given} {SLAVIC_PATRONYMICS[i % len(SLAVIC_PATRONYMICS)]} {surname}", f"{given} {SLAVIC_PATRONYMICS[(i + 3) % len(SLAVIC_PATRONYMICS)]} {surname}", False, "Fresh holdout same given and surname with different patronymic.")
    for i in range(25):
        given = SLAVIC_GIVEN[(i + 2) % len(SLAVIC_GIVEN)]
        patronymic = SLAVIC_PATRONYMICS[(i + 7) % len(SLAVIC_PATRONYMICS)]
        surname = SLAVIC_SURNAMES[(i + i // len(SLAVIC_SURNAMES)) % len(SLAVIC_SURNAMES)]
        other = SLAVIC_SURNAMES[(i + 4 + i // len(SLAVIC_SURNAMES)) % len(SLAVIC_SURNAMES)]
        _add(rows, "slavic_patronymic", f"{given} {patronymic} {surname}", f"{given} {patronymic} {other}", False, "Fresh holdout same given and patronymic with different surname.")
    return rows


def build_south_indian() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(25):
        expansion = SOUTH_INDIAN_EXPANSIONS[i % len(SOUTH_INDIAN_EXPANSIONS)]
        final = SOUTH_INDIAN_FINALS[(i + i // len(SOUTH_INDIAN_FINALS)) % len(SOUTH_INDIAN_FINALS)]
        _add(rows, "south_indian_initials", f"{_initial(expansion)} {final}", f"{expansion} {final}", True, "Fresh holdout leading initial expansion.")
    for i in range(25):
        first = SOUTH_INDIAN_EXPANSIONS[i % len(SOUTH_INDIAN_EXPANSIONS)]
        second = SOUTH_INDIAN_EXPANSIONS[(i + 4) % len(SOUTH_INDIAN_EXPANSIONS)]
        final = SOUTH_INDIAN_FINALS[(i + 5 + i // len(SOUTH_INDIAN_FINALS)) % len(SOUTH_INDIAN_FINALS)]
        _add(rows, "south_indian_initials", f"{_initial(first)} {_initial(second)} {final}", f"{first} {second} {final}", True, "Fresh holdout multiple initial expansion.")
    for i in range(25):
        final = SOUTH_INDIAN_FINALS[(i + i // len(SOUTH_INDIAN_FINALS)) % len(SOUTH_INDIAN_FINALS)]
        _add(rows, "south_indian_initials", f"{_initial(SOUTH_INDIAN_EXPANSIONS[i % len(SOUTH_INDIAN_EXPANSIONS)])} {final}", f"{_initial(SOUTH_INDIAN_EXPANSIONS[(i + 3) % len(SOUTH_INDIAN_EXPANSIONS)])} {final}", False, "Fresh holdout same final token with different initial.")
    for i in range(25):
        expansion = SOUTH_INDIAN_EXPANSIONS[(i + 2) % len(SOUTH_INDIAN_EXPANSIONS)]
        final = SOUTH_INDIAN_FINALS[(i + i // len(SOUTH_INDIAN_FINALS)) % len(SOUTH_INDIAN_FINALS)]
        other = SOUTH_INDIAN_FINALS[(i + 4 + i // len(SOUTH_INDIAN_FINALS)) % len(SOUTH_INDIAN_FINALS)]
        _add(rows, "south_indian_initials", f"{_initial(expansion)} {final}", f"{_initial(expansion)} {other}", False, "Fresh holdout same initial with different final token.")
    return rows


def build_particles() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(25):
        given = GIVEN[i]
        particle = PARTICLES[i % len(PARTICLES)]
        surname = PARTICLE_SURNAMES[i % len(PARTICLE_SURNAMES)]
        _add(rows, "particles", f"{given} {particle} {surname}", f"{given} {surname}", True, "Fresh holdout particle omitted.")
    for i in range(25):
        given = GIVEN[i + 10]
        particle = PARTICLES[(i + 3) % len(PARTICLES)]
        surname = PARTICLE_SURNAMES[(i + 5) % len(PARTICLE_SURNAMES)]
        _add(rows, "particles", f"{given} {particle} {surname}", f"{given} {particle.title()}{surname}", True, "Fresh holdout particle merged into surname.")
    for i in range(25):
        given = GIVEN[i]
        particle = PARTICLES[i % len(PARTICLES)]
        _add(rows, "particles", f"{given} {particle} {PARTICLE_SURNAMES[i % len(PARTICLE_SURNAMES)]}", f"{given} {particle} {PARTICLE_SURNAMES[(i + 4) % len(PARTICLE_SURNAMES)]}", False, "Fresh holdout shared particle with different surname.")
    for i in range(25):
        particle = PARTICLES[(i + 2) % len(PARTICLES)]
        surname = PARTICLE_SURNAMES[(i + 7) % len(PARTICLE_SURNAMES)]
        _add(rows, "particles", f"{GIVEN[i]} {particle} {surname}", f"{GIVEN[i + 1]} {particle} {surname}", False, "Fresh holdout same particle surname with different given name.")
    return rows


def build_hyphenated() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(25):
        given = GIVEN[i]
        left = SURNAMES[i]
        right = SURNAMES[i + 10]
        _add(rows, "hyphenated_multiword_surname", f"{given} {left}-{right}", f"{given} {left} {right}", True, "Fresh holdout hyphenated surname split into words.")
    for i in range(25):
        first = GIVEN[i]
        second = GIVEN[i + 15]
        surname = SURNAMES[i + 20]
        _add(rows, "hyphenated_multiword_surname", f"{first} {second} {surname}", f"{first}-{second} {surname}", True, "Fresh holdout compound given name hyphenation.")
    for i in range(25):
        given = GIVEN[i]
        left = SURNAMES[i]
        _add(rows, "hyphenated_multiword_surname", f"{given} {left}-{SURNAMES[i + 8]}", f"{given} {left}-{SURNAMES[i + 9]}", False, "Fresh holdout shared first surname component with different second component.")
    for i in range(25):
        surname = SURNAMES[i + 25]
        _add(rows, "hyphenated_multiword_surname", f"{GIVEN[i]} {GIVEN[i + 12]} {surname}", f"{GIVEN[i]} {GIVEN[i + 13]} {surname}", False, "Fresh holdout same surname with different compound given-name component.")
    return rows


def build_mononym() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    suffixes = ["", " Solo", " Prime"]
    for i in range(50):
        name = MONONYMS[i % len(MONONYMS)]
        suffix = suffixes[i // len(MONONYMS)]
        _add(rows, "mononym", name, f"{name}{suffix}", True, "Fresh holdout mononym exact or expanded single-name record.")
    for i in range(50):
        _add(rows, "mononym", MONONYMS[i % len(MONONYMS)], MONONYM_NEGATIVES[i % len(MONONYM_NEGATIVES)], False, "Fresh holdout similar-looking but different single-token names.")
    return rows


def build_transliteration() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(50):
        primary_given, variant_given = TRANSLITERATION_SPELLINGS[i % len(TRANSLITERATION_SPELLINGS)]
        surname = SURNAMES[(i * 3) % len(SURNAMES)]
        _add(rows, "transliteration_variants", f"{primary_given} {surname}", f"{variant_given} {surname}", True, "Fresh holdout romanized spelling variant.")
    for i in range(50):
        primary_given, _ = TRANSLITERATION_SPELLINGS[i % len(TRANSLITERATION_SPELLINGS)]
        surname = SURNAMES[(i * 5) % len(SURNAMES)]
        _add(rows, "transliteration_variants", f"{primary_given} {surname}", f"{GIVEN[(i + 6) % len(GIVEN)]} {SURNAMES[(i * 5 + 7) % len(SURNAMES)]}", False, "Fresh holdout different romanized-looking names.")
    return rows


def build_chinese_romanization() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(50):
        family_a, family_b = ROMANIZATION_TRUE[i % len(ROMANIZATION_TRUE)]
        first_given = CHINESE_GIVEN[(i + i // len(CHINESE_GIVEN)) % len(CHINESE_GIVEN)]
        second_given = CHINESE_GIVEN[(i + 5 + i // len(CHINESE_GIVEN)) % len(CHINESE_GIVEN)]
        third_given = EAST_ASIAN_GIVEN[(i // len(CHINESE_GIVEN)) % len(EAST_ASIAN_GIVEN)]
        given = f"{first_given} {second_given} {third_given}"
        _add(rows, "chinese_romanization", f"{family_a} {given}", f"{family_b} {given}", True, "Fresh holdout known romanization variant.")
    for i in range(50):
        family = CHINESE_FAMILIES[i % len(CHINESE_FAMILIES)]
        given = CHINESE_GIVEN[(i + i // len(CHINESE_GIVEN)) % len(CHINESE_GIVEN)]
        other = CHINESE_GIVEN[(i + 3 + i // len(CHINESE_GIVEN)) % len(CHINESE_GIVEN)]
        _add(rows, "chinese_romanization", f"{family} {given}", f"{family} {other}", False, "Fresh holdout same romanized family name with different given token.")
    return rows


def build_nicknames() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for i in range(50):
        formal, nickname = NICKNAMES[i % len(NICKNAMES)]
        surname = SURNAMES[(i + 7) % len(SURNAMES)]
        _add(rows, "nicknames_diminutives", f"{formal} {surname}", f"{nickname} {surname}", True, "Fresh holdout common nickname/diminutive variant.")
    for i in range(50):
        formal, _ = NICKNAMES[i % len(NICKNAMES)]
        surname = SURNAMES[(i + 18) % len(SURNAMES)]
        _add(rows, "nicknames_diminutives", f"{formal} {surname}", f"{GIVEN[(i + 8) % len(GIVEN)]} {surname}", False, "Fresh holdout shared surname with different given name.")
    return rows


BUILDERS = [
    build_arabic,
    build_chinese_romanization,
    build_east_asian,
    build_hyphenated,
    build_mononym,
    build_nicknames,
    build_particles,
    build_slavic,
    build_south_indian,
    build_spanish,
    build_transliteration,
    build_western,
]


def build_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for build_family in BUILDERS:
        family_rows = build_family()
        if len(family_rows) != ROWS_PER_FAMILY:
            raise ValueError(f"{build_family.__name__} produced {len(family_rows)} rows")
        rows.extend(family_rows)

    for index, row in enumerate(rows, start=1):
        row["pair_id"] = f"ho-{index:04d}"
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
