"""Detect broad Unicode scripts used in personal-name strings."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import sys
import unicodedata


SCRIPT_RANGES = {
    "Latin": ((0x0041, 0x007A), (0x00C0, 0x024F), (0x1E00, 0x1EFF)),
    "Arabic": ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF)),
    "Cyrillic": ((0x0400, 0x04FF), (0x0500, 0x052F)),
    "Han": ((0x4E00, 0x9FFF), (0x3400, 0x4DBF)),
    "Hiragana": ((0x3040, 0x309F),),
    "Katakana": ((0x30A0, 0x30FF),),
    "Hangul": ((0xAC00, 0xD7AF),),
    "Devanagari": ((0x0900, 0x097F),),
    "Greek": ((0x0370, 0x03FF),),
    "Hebrew": ((0x0590, 0x05FF),),
}


@dataclass(frozen=True)
class ScriptDetection:
    """Script detection result for a name string."""

    input_text: str
    dominant_script: str
    script_counts: dict[str, int]
    has_multiple_scripts: bool


def detect_char_script(char: str) -> str:
    """Return a broad script label for one character."""
    if char.isspace() or unicodedata.category(char).startswith("P"):
        return "Ignored"

    codepoint = ord(char)
    for script, ranges in SCRIPT_RANGES.items():
        if any(start <= codepoint <= end for start, end in ranges):
            return script

    if char.isdigit():
        return "Ignored"
    return "Other"


def detect_script(text: str) -> ScriptDetection:
    """Detect the dominant broad Unicode script in a name string."""
    counts = Counter(
        script for char in text for script in [detect_char_script(char)] if script != "Ignored"
    )

    if not counts:
        dominant_script = "Unknown"
    else:
        dominant_script = counts.most_common(1)[0][0]

    return ScriptDetection(
        input_text=text,
        dominant_script=dominant_script,
        script_counts=dict(counts),
        has_multiple_scripts=len(counts) > 1,
    )


def main(argv: list[str] | None = None) -> int:
    """Print script detection results for names passed on the command line."""
    names = argv if argv is not None else sys.argv[1:]
    if not names:
        names = ["Gabriel Garcia Marquez", "محمد بن سلمان", "習近平", "Иван Соколов"]

    for name in names:
        result = detect_script(name)
        print(f"{name} -> {result.dominant_script} {result.script_counts}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

