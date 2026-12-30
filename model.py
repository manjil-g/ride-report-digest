"""Ask Claude for a draft."""
import json

import anthropic

from reports import totals

MODEL = "claude-opus-5-6"
INSTRUCTIONS = """\
You write the monthly newsletter for Marrowby Wheelers, a friendly cycling club.

Write a short opening and three to five items from the ride reports. Keep each item to two or three plain sentences.

- Copy figures exactly as the reports give them. Don't round them, add them up or work out new ones.
- The opening can only use figures from the totals.
- List the reports each item came from in its sources, and only use figures from those reports.
- Leave out anything the reports don't say."""


class NoDraft(ValueError):
    """Claude didn't return a draft we can use."""


def ask_claude(reports, client=None):
    try:
        response = (client or anthropic.Anthropic()).beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=INSTRUCTIONS,
            messages=[{"role": "user", "content": prompt(reports)}],
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema(reports)}},
            # If Claude declines, let another model try within the same request.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as error:
        raise NoDraft("Claude didn’t accept your sign-in or API key.") from error
    except anthropic.RateLimitError as error:
        raise NoDraft("Claude is limiting requests. Try again in a few minutes.") from error
    except anthropic.APIStatusError as error:
        raise NoDraft(f"Claude returned an error ({error.status_code}): {error.message}") from error
    except anthropic.APIConnectionError as error:
        raise NoDraft("Couldn’t reach Claude. Check your connection.") from error
    except TypeError as error:
        # The SDK's way of saying that it found no sign-in or key.
        if "authentication" not in str(error):
            raise
        raise NoDraft("Sign in with “ant auth login” or set ANTHROPIC_API_KEY first.") from error

    # Anything else means the reply was refused or cut short, even if some of it is readable.
    if response.stop_reason != "end_turn":
        raise NoDraft(f"Claude stopped before finishing the draft: {response.stop_reason}.")
    text = next((block.text for block in reversed(response.content) if block.type == "text"), "")
    try:
        return json.loads(text)
    except ValueError as error:
        raise NoDraft("Claude’s reply wasn’t a readable draft.") from error


def prompt(reports):
    texts = "\n\n".join(f'<report id="{report.id}">\n{report.text}\n</report>' for report in reports)
    return f"<totals>{totals(reports)}</totals>\n\n{texts}"


def schema(reports):
    """Describe the draft's shape. Sources can only be reports that exist."""
    text = {"type": "string"}
    sources = {"type": "array", "items": {"type": "string", "enum": [report.id for report in reports]}}
    item = closed_object(title=text, text=text, sources=sources)
    return closed_object(opening=text, items={"type": "array", "items": item})


def closed_object(**properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}
