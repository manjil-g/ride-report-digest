from decimal import Decimal

import pytest

from figures import find_figures, wrong_figures


def found(text):
    return [(figure.value, figure.unit) for figure in find_figures(text)]


@pytest.mark.parametrize(
    "text, value, unit",
    [
        ("62 km", "62", "km"),
        ("62km", "62", "km"),
        ("a 62-kilometre loop", "62", "km"),
        ("1,240 m of climbing", "1240", "m"),
        ("1.2 km", "1.2", "km"),
        ("24 km/h", "24", "km/h"),
        ("£312.50", "312.50", "£"),
        ("the 6th June", "6", "june"),
        ("fourteen riders", "14", "riders"),
        ("twenty-two people", "22", "riders"),
        ("eight of us", "8", "riders"),
        ("one puncture", "1", "punctures"),
        ("5 months", "5", None),
        ("It was 27.", "27", None),
        ("a hundred riders", "100", "riders"),
        ("three hundred and eight kilometres", "308", "km"),
        ("three thousand and ninety metres", "3090", "m"),
        ("June 6th", "6", "june"),
        ("8:45", "8.45", "time"),
        ("9 am", "9", "time"),
        ("7 may come back", "7", None),
    ],
)
def test_a_figure_is_read_with_its_unit(text, value, unit):
    assert found(text) == [(Decimal(value), unit)]


@pytest.mark.parametrize("text", ["one of the best days", "someone often waited", "the A28 and the B2068", "no figures", "a thousandth"])
def test_ordinary_words_and_road_names_are_not_figures(text):
    assert found(text) == []


def test_every_number_in_a_run_is_checked():
    assert [value for value, _ in found("Of the 17, 7 did 12,14 and 1.2.3")] == [17, 7, 12, 14, Decimal("1.2"), 3]


@pytest.mark.parametrize(
    "draft",
    ["We rode 62 km.", "Fourteen of us rode 62 kilometres.", "A 62 with 14 riders.", "On 6 June, one puncture took 9 minutes."],
)
def test_figures_from_the_source_are_accepted(draft):
    source = "Saturday 6 June 2026 · 62 km · 14 riders. One puncture, sorted in 9 minutes."
    assert wrong_figures(draft, source) == []


@pytest.mark.parametrize(
    "draft, wrong",
    [
        ("We rode 64 km.", "64 km"),
        ("We rode 62 miles.", "62 miles"),  # The right number with the wrong unit.
        ("There were 6 riders.", "6 riders"),  # 6 is the date.
        ("It was 7 June.", "7 June"),
        ("About 60 km.", "60 km"),
        ("Sixteen riders came.", "Sixteen riders"),
        ("It took 2 punctures.", "2 punctures"),
    ],
)
def test_figures_that_are_not_in_the_source_are_caught(draft, wrong):
    source = "Saturday 6 June 2026 · 62 km · 14 riders. One puncture, sorted in 9 minutes."
    assert [figure.text for figure in wrong_figures(draft, source)] == [wrong]


def test_a_time_is_checked_as_a_whole():
    source = "Left at 8:45. One puncture took 9 minutes and 30 people helped."
    assert wrong_figures("We left at 8:45, or 8.45 if you prefer.", source) == []
    assert [figure.text for figure in wrong_figures("We left at 9:30.", source)] == ["9:30"]


def test_a_number_without_a_unit_does_not_prove_one_with_a_unit():
    source = "We split into two groups. One puncture."
    assert [figure.text for figure in wrong_figures("We had two punctures.", source)] == ["two punctures"]
