"""Turn a month of ride reports into a newsletter, but only if every figure checks out."""
import argparse
import json
import sys
from pathlib import Path

from figures import wrong_figures
from reports import read_reports, totals

HERE = Path(__file__).parent


def check_draft(draft, reports):
    """List what's wrong with a draft. An empty list means it can be used."""
    if not isinstance(draft, dict) or not is_text(draft.get("opening")):
        return ["The draft has no opening."]
    if not isinstance(draft.get("items"), list) or not draft["items"]:
        return ["The draft has no items."]

    problems = [
        f"The opening says “{figure.text}”, which isn’t in the totals."
        for figure in wrong_figures(draft["opening"], totals(reports))
    ]
    for number, item in enumerate(draft["items"], 1):
        problems += check_item(item, number, {report.id: report.text for report in reports})
    return problems


def check_item(item, number, texts):
    if not isinstance(item, dict) or not is_text(item.get("title")) or not is_text(item.get("text")):
        return [f"Item {number} needs a title and some text."]
    title, sources = item["title"], item.get("sources")
    if not isinstance(sources, list) or not sources:
        return [f"“{title}” doesn’t say which report it came from."]
    unknown = [str(source) for source in sources if not isinstance(source, str) or source not in texts]
    if unknown:
        return [f"“{title}” names a report that doesn’t exist: {', '.join(unknown)}."]

    # Only the reports this item names count. A real figure from another ride is still wrong here.
    source_text = "\n\n".join(texts[source] for source in sources)
    return [
        f"“{title}” says “{figure.text}”, which isn’t in {' or '.join(sources)}."
        for part in (title, item["text"])
        for figure in wrong_figures(part, source_text)
    ]


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def newsletter(draft):
    items = [f"## {item['title']}\n\n{item['text']}" for item in draft["items"]]
    return "\n\n".join(["# Marrowby Wheelers", draft["opening"], *items])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, default=HERE / "ride_reports" / "2026-06", help="a folder of ride reports")
    where = parser.add_mutually_exclusive_group()
    where.add_argument("--draft", type=Path, default=HERE / "drafts" / "june.json", help="a saved draft to check")
    where.add_argument("--ask-claude", action="store_true", help="write a new draft with Claude, which costs money")
    options = parser.parse_args(argv)

    try:
        reports = read_reports(options.reports)
        draft = new_draft(reports) if options.ask_claude else read_draft(options.draft)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    problems = check_draft(draft, reports)
    if problems:
        print("Draft rejected.", *(f"- {problem}" for problem in problems), sep="\n", file=sys.stderr)
        return 1
    print(newsletter(draft))
    return 0


def new_draft(reports):
    # Imported here so that saved drafts work without installing anything.
    try:
        from model import ask_claude
    except ModuleNotFoundError as error:
        raise ValueError("Install the requirements first: pip install -r requirements.txt") from error
    return ask_claude(reports)


def read_draft(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as error:
        raise ValueError(f"Couldn’t read {path}: {error}") from error


if __name__ == "__main__":
    sys.exit(main())
