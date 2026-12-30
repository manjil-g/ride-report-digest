"""Read a month of ride reports."""
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

DETAILS = re.compile(r"(?P<day>.+?) · (?P<km>\d+(?:\.\d+)?) km · (?P<climb>[\d,]+) m climbing · \d+ riders?")
EXAMPLE = "Saturday 6 June 2026 · 62 km · 540 m climbing · 14 riders"


@dataclass(frozen=True)
class Report:
    id: str
    day: date
    km: Decimal
    climb: int
    text: str


def read_reports(folder):
    """Read every report in the folder, oldest first."""
    reports = [read_report(path) for path in sorted(Path(folder).glob("*.md"))]
    if not reports:
        raise ValueError(f"No reports found in {folder}.")
    return reports


def read_report(path):
    text = path.read_text(encoding="utf-8").strip()
    try:
        day = date.fromisoformat(path.stem)
    except ValueError:
        raise ValueError(f"{path.name} should be named after its date, like 2026-06-06.md.") from None
    details = DETAILS.fullmatch("".join(text.splitlines()[1:2]).strip())
    if not details or details["day"] != f"{day:%A} {day.day} {day:%B %Y}":
        raise ValueError(f"The second line of {path.name} should match its date and look like “{EXAMPLE}”.")
    return Report(path.stem, day, Decimal(details["km"]), int(details["climb"].replace(",", "")), text)


def totals(reports):
    """Add the month up in code, so the AI never has to do the sums."""
    km = sum(report.km for report in reports)
    climb = sum(report.climb for report in reports)
    return f"{reports[0].day:%B %Y}: {len(reports)} rides, {km:,} km and {climb:,} m of climbing."
