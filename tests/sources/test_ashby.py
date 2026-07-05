import json
from pathlib import Path

import pytest

from src.sources.ashby import AshbySource

FIXTURE = Path(__file__).parent.parent / "fixtures" / "ashby" / "ramp_jobs.json"


@pytest.fixture
def fixture_data():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_normalizes_ashby_jobs(monkeypatch, fixture_data):
    monkeypatch.setattr("src.sources.ashby.http_get_json", lambda *a, **kw: fixture_data)

    postings = AshbySource().fetch_jobs("ramp", "Ramp")
    raw_jobs = fixture_data["jobs"]

    assert len(postings) == len(raw_jobs)

    first, raw = postings[0], raw_jobs[0]
    assert first.ats == "ashby"
    assert first.external_id == raw["id"]
    assert first.title == raw["title"]
    assert first.location == raw["location"]
    assert first.department == raw["department"]
    assert first.employment_type == raw["employmentType"]
    assert first.apply_url == raw["applyUrl"]
    assert first.job_url == raw["jobUrl"]
    assert first.remote_type == raw["workplaceType"].lower()


def test_unknown_workplace_type_falls_back_to_unknown(fixture_data, monkeypatch):
    fixture_data["jobs"][0]["workplaceType"] = "SomethingElse"
    monkeypatch.setattr("src.sources.ashby.http_get_json", lambda *a, **kw: fixture_data)

    posting = AshbySource().fetch_jobs("ramp", "Ramp")[0]
    assert posting.remote_type == "unknown"


def test_missing_department_falls_back_to_team(fixture_data, monkeypatch):
    fixture_data["jobs"][0]["department"] = None
    fixture_data["jobs"][0]["team"] = "Growth Marketing"
    monkeypatch.setattr("src.sources.ashby.http_get_json", lambda *a, **kw: fixture_data)

    posting = AshbySource().fetch_jobs("ramp", "Ramp")[0]
    assert posting.department == "Growth Marketing"
