from typing import Any

import pytest

from src.core.ports import LLMClient
from src.core.schemas import CVProfile
from src.parsing.cv_parser import parse_cv

VALID_CV_JSON = {
    "full_name": "Ada Lovelace",
    "contact": {"email": "ada@example.com", "phone": None, "location": "London", "links": []},
    "summary": "Mathematician and writer.",
    "skills": ["Analytical Engines", "Algorithms"],
    "experience": [
        {
            "company": "Analytical Engine Project",
            "role": "Mathematician",
            "start": "1842",
            "end": "1843",
            "bullets": ["Wrote the first published algorithm intended for a machine."],
        }
    ],
    "education": ["Self-taught mathematics"],
    "languages": ["English"],
    "seniority_estimate": "senior",
    "target_roles": ["Mathematician"],
}

INVALID_CV_JSON_MISSING_NAME = {k: v for k, v in VALID_CV_JSON.items() if k != "full_name"}


class FakeLLMClient(LLMClient):
    """Returns queued JSON responses in order, never hits a real LLM."""

    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self._responses = list(responses)
        self.calls = 0

    def complete_json(self, *, system: str, prompt: str, model: str) -> dict[str, Any]:
        self.calls += 1
        return self._responses.pop(0)

    def complete_text(self, *, system: str, prompt: str, model: str) -> str:
        raise NotImplementedError


def test_valid_response_on_first_attempt(monkeypatch):
    monkeypatch.setattr("src.parsing.cv_parser.extract_text", lambda path: "raw cv text")
    llm = FakeLLMClient([VALID_CV_JSON])

    raw_text, cv = parse_cv("fake.pdf", llm, model="fake-model")

    assert raw_text == "raw cv text"
    assert isinstance(cv, CVProfile)
    assert cv.full_name == "Ada Lovelace"
    assert cv.skills == ["Analytical Engines", "Algorithms"]
    assert llm.calls == 1


def test_retries_once_on_invalid_response_then_succeeds(monkeypatch):
    monkeypatch.setattr("src.parsing.cv_parser.extract_text", lambda path: "raw cv text")
    llm = FakeLLMClient([INVALID_CV_JSON_MISSING_NAME, VALID_CV_JSON])

    _, cv = parse_cv("fake.pdf", llm, model="fake-model")

    assert cv.full_name == "Ada Lovelace"
    assert llm.calls == 2


def test_gives_up_after_two_invalid_responses(monkeypatch):
    monkeypatch.setattr("src.parsing.cv_parser.extract_text", lambda path: "raw cv text")
    llm = FakeLLMClient([INVALID_CV_JSON_MISSING_NAME, INVALID_CV_JSON_MISSING_NAME])

    with pytest.raises(ValueError, match="after 2 attempts"):
        parse_cv("fake.pdf", llm, model="fake-model")

    assert llm.calls == 2


def test_empty_extracted_text_raises_before_calling_llm(monkeypatch):
    monkeypatch.setattr("src.parsing.cv_parser.extract_text", lambda path: "")
    llm = FakeLLMClient([VALID_CV_JSON])

    with pytest.raises(ValueError, match="Could not extract"):
        parse_cv("fake.pdf", llm, model="fake-model")

    assert llm.calls == 0
