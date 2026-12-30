import pytest

from conftest import ROOT
from digest import check_draft, main, newsletter
from reports import read_reports, totals

JUNE = ROOT / "ride_reports" / "2026-06"


@pytest.fixture
def reports():
    return read_reports(JUNE)


def draft(text="We rode 62 km.", sources=("2026-06-06",), title="A ride", opening="Six rides and 308 km."):
    return {"opening": opening, "items": [{"title": title, "text": text, "sources": list(sources)}]}


def test_totals_are_worked_out_from_the_reports(reports):
    assert totals(reports) == "June 2026: 6 rides, 308 km and 3,090 m of climbing."


@pytest.mark.parametrize("details", ["Saturday, about 50 km", "Tuesday 2 June 2026 · 50 km · 300 m climbing · 9 riders"])
def test_a_report_with_a_wrong_or_unreadable_heading_is_named(tmp_path, details):
    (tmp_path / "2026-06-01.md").write_text(f"# A ride\n{details}\n\nIt was nice.", encoding="utf-8")
    with pytest.raises(ValueError, match="2026-06-01.md"):
        read_reports(tmp_path)


def test_a_folder_without_reports_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="No reports"):
        read_reports(tmp_path)


def test_a_draft_that_matches_the_reports_passes(reports):
    assert check_draft(draft(), reports) == []


def test_a_figure_must_come_from_the_ride_the_item_is_about(reports):
    # 118 km is real, but it's from the ride to Saltmere on 20 June.
    problems = check_draft(draft("We rode 118 km."), reports)
    assert problems == ["“A ride” says “118 km”, which isn’t in 2026-06-06."]


def test_an_item_can_use_more_than_one_report(reports):
    assert check_draft(draft("We rode 62 km, then 118 km.", ["2026-06-06", "2026-06-20"]), reports) == []


def test_the_title_is_checked_too(reports):
    assert len(check_draft(draft(title="Our 70 km Saturday"), reports)) == 1


def test_the_opening_can_only_use_the_totals(reports):
    assert check_draft(draft(opening="We rode 318 km."), reports) == ["The opening says “318 km”, which isn’t in the totals."]


@pytest.mark.parametrize("sources", [[], ["2026-06-07"], ["2026-06-06", "made-up"]])
def test_an_item_needs_real_sources(reports, sources):
    # There's no figure in this one, so only its sources can be the problem.
    assert len(check_draft(draft("It was a lovely day.", sources), reports)) == 1


@pytest.mark.parametrize(
    "broken",
    [
        {},
        [],
        {"opening": "Hello", "items": []},
        {"opening": "", "items": [{"title": "A", "text": "B", "sources": ["2026-06-06"]}]},
        {"opening": "Hello", "items": [{"title": "A", "sources": ["2026-06-06"]}]},
        {"opening": "Hello", "items": ["A ride"]},
        {"opening": "Hello", "items": [{"title": "A", "text": 5, "sources": "2026-06-06"}]},
    ],
)
def test_an_incomplete_draft_is_rejected_without_crashing(reports, broken):
    assert check_draft(broken, reports)


def test_the_saved_draft_becomes_a_newsletter(capsys):
    assert main([]) == 0
    assert capsys.readouterr().out.startswith("# Marrowby Wheelers\n")


def test_the_wrong_draft_is_rejected_and_never_printed_as_a_newsletter(capsys):
    assert main(["--draft", str(ROOT / "drafts" / "wrong-figures.json")]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err.startswith("Draft rejected.")
    assert output.err.count("\n- ") == 3


@pytest.mark.parametrize("content", ["not json", None])
def test_an_unreadable_draft_file_is_explained(tmp_path, capsys, content):
    path = tmp_path / "draft.json"
    if content:
        path.write_text(content)
    assert main(["--draft", str(path)]) == 1
    assert "draft.json" in capsys.readouterr().err


def test_the_newsletter_lists_every_item():
    text = newsletter({"opening": "Hello.", "items": [{"title": "One", "text": "First."}, {"title": "Two", "text": "Second."}]})
    assert text == "# Marrowby Wheelers\n\nHello.\n\n## One\n\nFirst.\n\n## Two\n\nSecond."
