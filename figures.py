"""Find the figures in a piece of text and check them against a source."""
import re
from dataclasses import dataclass
from decimal import Decimal

ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
WORD_VALUES = {"a": 1} | {word: n for n, word in enumerate(ONES)} | {word: n for n, word in zip(range(20, 100, 10), TENS)}

# Different ways of writing the same unit. Longer ones come first, so "km/h" isn't read as "km".
UNITS = {
    "km/h": r"km/h|kmh|kph|kilomet(?:re|er)s? (?:an|per) hour",
    "km": r"kms?|kilomet(?:re|er)s?",
    "mph": r"mph|miles? (?:an|per) hour",
    "miles": r"miles?|mi",
    "minutes": r"minutes?|mins?",
    "m": r"m|met(?:re|er)s?",
    "hours": r"hours?|hrs?",
    "seconds": r"seconds?|secs?",
    "time": r"[ap]m|o[’']clock",
    "degrees": r"degrees?|°\s?C|°",
    "£": r"pounds?",
    "riders": r"riders?|people|person|cyclists?|of us",
    "rides": r"rides?",
    "punctures": r"punctures?",
    "times": r"times?",
}
# Months need their capital letter, so "7 may come back" isn't read as a date.
MONTHS = "January February March April May June July August September October November December".split()
UNITS |= {month.lower(): f"(?-i:{month}|{month[:3]})" for month in MONTHS}

ONE = "|".join(sorted(ONES, key=len, reverse=True))
SMALL = rf"(?:(?:{'|'.join(TENS)})(?:[-\s](?:{ONE}))?|{ONE})"
HUNDREDS = rf"(?:(?:{SMALL}|a)\s+hundred(?:(?:\s+and)?\s+{SMALL})?|{SMALL})"
WORDS = rf"(?:(?:{HUNDREDS}|a)\s+thousand(?:,?(?:\s+and)?\s+{HUNDREDS})?|{HUNDREDS})"
DIGITS = r"\d{1,2}:\d{2}(?!\d)|\d{1,3}(?:,\d{3})+(?!\d)(?:\.\d+)?|\d+(?:\.\d+)?"

FIGURE = re.compile(
    rf"(?<![^\W_])(?:(?P<pounds>£)\s?|(?P<month>(?-i:{'|'.join(MONTHS)}))\s+)?"
    rf"(?:(?P<digits>{DIGITS})(?:st|nd|rd|th)?|(?P<words>{WORDS})(?![^\W_]))"
    rf"(?:[\s-]*(?:{'|'.join(f'(?P<u{n}>{pattern})' for n, pattern in enumerate(UNITS.values()))})(?![^\W_]))?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Figure:
    text: str
    value: Decimal
    unit: str | None


def find_figures(text):
    """List every figure in the text, whether it's written in digits or in words."""
    figures = []
    for match in FIGURE.finditer(text):
        digits, unit = match["digits"], unit_of(match)
        if digits:
            # 8:45 becomes 8.45, so "8.45" and "8:45" are the same time.
            value = Decimal(digits.replace(",", "").replace(":", "."))
        else:
            value = Decimal(read_words(match["words"]))
            if value == 1 and unit is None:
                continue  # "One of the best days" isn't a figure.
        figures.append(Figure(match[0].strip(), value, unit))
    return figures


def unit_of(match):
    for n, unit in enumerate(UNITS):
        if match[f"u{n}"]:
            return unit
    if match["pounds"]:
        return "£"
    if match["digits"] and ":" in match["digits"]:
        return "time"
    return match["month"].lower() if match["month"] else None


def read_words(words):
    """Turn "three hundred and eight" into 308."""
    total = current = 0
    for word in re.findall(r"[a-z]+", words.lower()):
        if word == "thousand":
            total, current = total + current * 1000, 0
        elif word == "hundred":
            current *= 100
        elif word != "and":
            current += WORD_VALUES[word]
    return total + current


def wrong_figures(draft, source):
    """List the figures in the draft that the source doesn't contain.

    A figure with a unit needs the same unit in the source. One without a unit only needs the number.
    """
    known = find_figures(source)
    with_unit = {(figure.value, figure.unit) for figure in known}
    values = {figure.value for figure in known}
    return [
        figure
        for figure in find_figures(draft)
        if (figure.value not in values if figure.unit is None else (figure.value, figure.unit) not in with_unit)
    ]
