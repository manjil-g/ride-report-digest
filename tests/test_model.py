import json
from types import SimpleNamespace

import anthropic
import pytest

from conftest import ROOT
from model import NoDraft, ask_claude
from reports import read_reports

DRAFT = {"opening": "Hello.", "items": []}


def pretend_claude(stop_reason="end_turn", text=json.dumps(DRAFT), error=None):
    """Stands in for the Claude client and keeps the request it was given."""
    requests = []

    def create(**request):
        requests.append(request)
        if error:
            raise error
        content = [SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=text)] if text else []
        return SimpleNamespace(stop_reason=stop_reason, content=content)

    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)), requests=requests)


@pytest.fixture
def reports():
    return read_reports(ROOT / "ride_reports" / "2026-06")


def test_the_draft_comes_back_as_data(reports):
    assert ask_claude(reports, client=pretend_claude()) == DRAFT


def test_claude_is_given_every_report_and_the_totals(reports):
    claude = pretend_claude()
    ask_claude(reports, client=claude)
    prompt = claude.requests[0]["messages"][0]["content"]
    assert "308 km" in prompt
    assert all(report.text in prompt for report in reports)


def test_claude_can_only_name_reports_that_exist(reports):
    claude = pretend_claude()
    ask_claude(reports, client=claude)
    schema = claude.requests[0]["output_config"]["format"]["schema"]
    allowed = schema["properties"]["items"]["items"]["properties"]["sources"]["items"]["enum"]
    assert allowed == [report.id for report in reports]


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens", "schema_enforcement_failed"])
def test_a_reply_that_stopped_early_is_not_used(reports, stop_reason):
    with pytest.raises(NoDraft, match=stop_reason):
        ask_claude(reports, client=pretend_claude(stop_reason))


@pytest.mark.parametrize("text", [None, "{", "Sure! Here it is"])
def test_a_reply_without_a_readable_draft_is_not_used(reports, text):
    with pytest.raises(NoDraft):
        ask_claude(reports, client=pretend_claude(text=text))


def api_error(kind, status):
    response = SimpleNamespace(status_code=status, headers={}, request=None)
    return kind("Something went wrong", response=response, body=None)


@pytest.mark.parametrize(
    "error, message",
    [
        (api_error(anthropic.AuthenticationError, 401), "sign-in or API key"),
        (api_error(anthropic.RateLimitError, 429), "limiting requests"),
        (api_error(anthropic.InternalServerError, 500), "500"),
        (anthropic.APIConnectionError(request=None), "connection"),
    ],
)
def test_a_failed_request_is_explained(reports, error, message):
    with pytest.raises(NoDraft, match=message):
        ask_claude(reports, client=pretend_claude(error=error))


def test_a_missing_key_is_explained(reports, monkeypatch, tmp_path):
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    with pytest.raises(NoDraft, match="ant auth login"):
        ask_claude(reports)


def test_a_bug_in_our_own_code_is_not_hidden(reports):
    with pytest.raises(TypeError, match="our mistake"):
        ask_claude(reports, client=pretend_claude(error=TypeError("our mistake")))
