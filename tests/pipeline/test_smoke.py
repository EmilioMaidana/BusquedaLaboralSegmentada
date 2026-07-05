"""Smoke test: job (fetched/normalized) -> match -> draft, with the LLM and
Embedder ports fully mocked. No real network calls to Ollama, sentence-transformers,
or any ATS. Uses the real Postgres/pgvector database (DATABASE_URL) but cleans up
every row it creates, identified by a unique per-run marker."""

import uuid
from typing import Any

import pytest

from src.config import settings
from src.core.ports import Embedder, LLMClient
from src.core.schemas import JobPosting
from src.db.models import Company, Draft, Job, Match, Profile
from src.db.session import SessionLocal
from src.generation.writer import generate_drafts_for_matches
from src.matching.scorer import embed_missing_jobs, score_profile

FAKE_DIM = settings.embedding_dim


class FakeEmbedder(Embedder):
    """Deterministic, non-zero embedding so cosine similarity is well-defined."""

    @property
    def dimension(self) -> int:
        return FAKE_DIM

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[0.01] * FAKE_DIM for _ in texts]


class QueuedLLMClient(LLMClient):
    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self._responses = list(responses)
        self.calls = 0

    def complete_json(self, *, system: str, prompt: str, model: str) -> dict[str, Any]:
        self.calls += 1
        return self._responses.pop(0)

    def complete_text(self, *, system: str, prompt: str, model: str) -> str:
        raise NotImplementedError


FIT_RESPONSE = {
    "fit_score": 90,
    "matched_skills": ["Python", "SQL"],
    "gaps": [],
    "seniority_match": "match",
    "language": "en",
    "recommend": True,
    "rationale": "Strong technical match for this smoke-tested role.",
}

DRAFT_RESPONSE = {
    "subject": "Application for Smoke Test Engineer",
    "body": "This is a smoke-tested draft body referencing Python and SQL from the profile.",
    "language": "en",
}


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def seeded_job_and_profile(db):
    marker = uuid.uuid4().hex[:8]

    company = Company(name=f"Smoke Co {marker}", ats_type="greenhouse", ats_token=f"smoke-{marker}")
    db.add(company)
    db.flush()

    posting = JobPosting(
        ats="greenhouse",
        company_token=company.ats_token,
        company_name=company.name,
        external_id=f"smoke-job-{marker}",
        title="Smoke Test Engineer",
        location="Remote",
        remote_type="remote",
        department="Engineering",
        employment_type="Full-time",
        description_text="We need a Python and SQL engineer for smoke testing.",
        description_html=None,
        apply_url="https://example.invalid/apply",
        job_url="https://example.invalid/job",
        salary_text=None,
        posted_at=None,
        language="en",
        content_hash=f"hash-{marker}",
    )
    job = Job(
        company_id=company.id,
        ats_type=posting.ats,
        external_id=posting.external_id,
        title=posting.title,
        location=posting.location,
        remote_type=posting.remote_type,
        department=posting.department,
        employment_type=posting.employment_type,
        description_text=posting.description_text,
        description_html=posting.description_html,
        apply_url=posting.apply_url,
        job_url=posting.job_url,
        salary_text=posting.salary_text,
        posted_at=posting.posted_at,
        language=posting.language,
        content_hash=posting.content_hash,
    )
    db.add(job)

    profile = Profile(
        name=f"smoke-profile-{marker}",
        role="developer",
        language="en",
        raw_text="Smoke test candidate with Python and SQL experience.",
        structured_json={
            "full_name": "Smoke Test Candidate",
            "contact": {
                "email": "smoke@example.invalid",
                "phone": None,
                "location": None,
                "links": [],
            },
            "summary": "Backend engineer.",
            "skills": ["Python", "SQL"],
            "experience": [],
            "education": [],
            "languages": ["en"],
            "seniority_estimate": "mid",
            "target_roles": ["developer"],
        },
        embedding=[0.01] * FAKE_DIM,
        cv_file_path="data/cvs/smoke-test-does-not-exist.pdf",
    )
    db.add(profile)
    db.commit()

    try:
        yield job, profile
    finally:
        db.query(Draft).filter(
            Draft.match_id.in_(db.query(Match.id).filter(Match.job_id == job.id))
        ).delete(synchronize_session=False)
        db.query(Match).filter(Match.job_id == job.id).delete(synchronize_session=False)
        db.query(Job).filter(Job.id == job.id).delete(synchronize_session=False)
        db.query(Profile).filter(Profile.id == profile.id).delete(synchronize_session=False)
        db.query(Company).filter(Company.id == company.id).delete(synchronize_session=False)
        db.commit()


def test_fetch_mock_to_match_to_draft(db, seeded_job_and_profile, monkeypatch):
    job, profile = seeded_job_and_profile
    # The dev DB already has hundreds of real jobs with the same language. Our
    # seeded job is the only one with this exact fake embedding, so it always
    # wins on cosine distance (0) — but score_profile still evaluates the whole
    # top-K, so cap it at 1 to keep this test isolated from unrelated real data.
    monkeypatch.setattr(settings, "match_top_k", 1)

    # 1. embeddings (fake embedder, no real model/network call)
    embedded = embed_missing_jobs(db, FakeEmbedder())
    assert embedded >= 1
    db.refresh(job)
    assert job.embedding is not None

    # 2. matching + fit analysis (fake LLM, no real Ollama call)
    llm = QueuedLLMClient([FIT_RESPONSE])
    new_matches = score_profile(db, llm, settings, profile)

    assert len(new_matches) == 1
    match = new_matches[0]
    assert match.job_id == job.id
    assert match.profile_id == profile.id
    assert match.status == "pending_review"
    assert match.llm_fit_score == 90
    assert match.matched_skills == ["Python", "SQL"]
    assert llm.calls == 1

    # 3. draft generation (same fake LLM, queued with the draft response)
    llm.calls = 0
    llm._responses = [DRAFT_RESPONSE]
    drafts_created = generate_drafts_for_matches(db, llm, settings, [match])

    assert drafts_created == 1
    draft = db.query(Draft).filter(Draft.match_id == match.id).one()
    assert draft.subject == DRAFT_RESPONSE["subject"]
    assert draft.body == DRAFT_RESPONSE["body"]
    assert draft.channel == "email"
    assert llm.calls == 1


def test_below_threshold_fit_does_not_create_a_match(db, seeded_job_and_profile, monkeypatch):
    job, profile = seeded_job_and_profile
    monkeypatch.setattr(settings, "match_top_k", 1)
    embed_missing_jobs(db, FakeEmbedder())

    low_fit = {**FIT_RESPONSE, "fit_score": 10, "recommend": False}
    llm = QueuedLLMClient([low_fit])

    new_matches = score_profile(db, llm, settings, profile)

    assert new_matches == []
    assert db.query(Match).filter(Match.job_id == job.id).count() == 0
