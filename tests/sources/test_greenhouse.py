import json
from pathlib import Path

import pytest

from src.sources.greenhouse import GreenhouseSource

FIXTURE = Path(__file__).parent.parent / "fixtures" / "greenhouse" / "gitlab_jobs.json"


@pytest.fixture
def fixture_data():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_normalizes_greenhouse_jobs(monkeypatch, fixture_data):
    monkeypatch.setattr("src.sources.greenhouse.http_get_json", lambda *a, **kw: fixture_data)

    postings = GreenhouseSource().fetch_jobs("gitlab", "GitLab")
    raw_jobs = fixture_data["jobs"]

    assert len(postings) == len(raw_jobs)

    first, raw = postings[0], raw_jobs[0]
    assert first.ats == "greenhouse"
    assert first.company_token == "gitlab"
    assert first.company_name == "GitLab"
    assert first.external_id == str(raw["id"])
    assert first.title == raw["title"]
    assert first.apply_url == raw["absolute_url"]
    assert first.job_url == raw["absolute_url"]
    assert first.location == raw["location"]["name"]
    assert first.posted_at is not None


def test_html_entities_are_unescaped_and_stripped_to_plain_text(fixture_data, monkeypatch):
    monkeypatch.setattr("src.sources.greenhouse.http_get_json", lambda *a, **kw: fixture_data)

    posting = GreenhouseSource().fetch_jobs("gitlab", "GitLab")[0]

    # Greenhouse double-encodes: content_html should be real markup after unescaping...
    assert "<p>" in posting.description_html or "<div" in posting.description_html
    # ...and description_text should have no leftover tags or HTML entities.
    assert "<" not in posting.description_text
    assert "&lt;" not in posting.description_text
    assert len(posting.description_text) > 0


def test_content_hash_is_stable_and_unique_per_job(fixture_data, monkeypatch):
    monkeypatch.setattr("src.sources.greenhouse.http_get_json", lambda *a, **kw: fixture_data)

    postings = GreenhouseSource().fetch_jobs("gitlab", "GitLab")
    hashes = [p.content_hash for p in postings]

    assert all(len(h) == 64 for h in hashes)  # sha256 hex digest
    assert len(hashes) == len(set(hashes))

    # re-fetching identical content must produce the identical hash (dedup relies on this)
    postings_again = GreenhouseSource().fetch_jobs("gitlab", "GitLab")
    assert postings[0].content_hash == postings_again[0].content_hash


def test_remote_type_defaults_to_unknown_without_remote_keyword(fixture_data, monkeypatch):
    fixture_data["jobs"][0]["location"] = {"name": "Berlin, Germany"}
    monkeypatch.setattr("src.sources.greenhouse.http_get_json", lambda *a, **kw: fixture_data)

    posting = GreenhouseSource().fetch_jobs("gitlab", "GitLab")[0]
    assert posting.remote_type == "unknown"
