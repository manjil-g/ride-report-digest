# Ride report digest

AI is good at turning a pile of notes into something people want to read. It can also get a number wrong while sounding completely sure of it.

This demo turns a cycling club’s ride reports into a monthly newsletter. Claude writes the draft, then ordinary code checks every figure against the reports. If one doesn’t match, the draft is rejected.

The club, the people and the rides are all made up.

## What it catches

There are two example drafts, both written for this demo. One is fine. The other has three wrong figures in it on purpose:

```text
$ python digest.py --draft drafts/wrong-figures.json
Draft rejected.
- The opening says “318 km”, which isn’t in the totals.
- “Cake for the air ambulance” says “£321.50”, which isn’t in 2026-06-27.
- “New to group riding?” says “31 km”, which isn’t in 2026-06-13.
```

The first is a wrong total and the second has two digits swapped. The third is harder to spot, because 31 km is a real distance from a different ride.

## How it works

1. **Code does the sums.** The month’s totals are added up in [`reports.py`](./reports.py), so the AI never has to.
2. **Every item names its reports.** Its figures are only checked against those, which is how the 31 km gets caught.
3. **Figures are compared with their units.** “62 km”, “62-kilometre” and “sixty-two kilometres” all match. A ride on 6 June doesn’t prove there were 6 riders. This part is in [`figures.py`](./figures.py).
4. **One wrong figure rejects the whole draft.** It says what’s wrong and where, and doesn’t try to fix it.

## What it can’t catch

- **Figures mixed up within one report.** The Saltmere ride was 118 km with a 3 km climb. A draft that swaps them would pass.
- **Amounts that aren’t written as plain numbers**, such as “a dozen”, “twice as far” or “the seventh of June”.
- **Wrong words.** The figures can all be right in a sentence that names the wrong person or gives the wrong impression. Someone should still read it before it’s sent.

It can also reject something true. “Two weeks later” might be right, but if no report says it, the draft fails. That’s the safer mistake to make.

## Run it

You’ll need Python 3.11 or later. The example drafts don’t need anything else.

```sh
python3 digest.py
python3 digest.py --draft drafts/wrong-figures.json
```

To have Claude write a new draft, which uses a paid API:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
.venv/bin/python digest.py --ask-claude
```

Run the tests with `.venv/bin/python -m pytest -q`. They use a stand-in for Claude, so they’re free and don’t need a key.
