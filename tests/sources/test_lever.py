import json
from pathlib import Path

import pytest

from src.sources.lever import LeverSource

FIXTURE = Path(__file__).parent.parent / "fixtures" / "lever" / "qonto_postings.json"


@pytest.fixture
def fixture_data():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_normalizes_lever_postings(monkeypatch, fixture_data):
    monkeypatch.setattr("src.sources.lever.http_get_json", lambda *a, **kw: fixture_data)

    postings = LeverSource().fetch_jobs("qonto", "Qonto")

    assert len(postings) == len(fixture_data)

    first, raw = postings[0], fixture_data[0]
    assert first.ats == "lever"
    assert first.external_id == raw["id"]
    assert first.title == raw["text"]
    assert first.location == raw["categories"]["location"]
    assert first.department == raw["categories"]["department"]
    assert first.employment_type == raw["categories"]["commitment"]
    assert first.apply_url == raw["applyUrl"]
    assert first.job_url == raw["hostedUrl"]
    assert first.remote_type == raw["workplaceType"]
    assert first.posted_at is not None


def test_unknown_workplace_type_falls_back_to_unknown(fixture_data, monkeypatch):
    fixture_data[0]["workplaceType"] = "some-new-value-lever-invents-later"
    monkeypatch.setattr("src.sources.lever.http_get_json", lambda *a, **kw: fixture_data)

    posting = LeverSource().fetch_jobs("qonto", "Qonto")[0]
    assert posting.remote_type == "unknown"


def test_uses_description_plain_without_html_leakage(fixture_data, monkeypatch):
    monkeypatch.setattr("src.sources.lever.http_get_json", lambda *a, **kw: fixture_data)

    posting = LeverSource().fetch_jobs("qonto", "Qonto")[0]
    assert posting.description_text == fixture_data[0]["descriptionPlain"]
