import logging

from sqlalchemy.orm import Session

from src.config import Settings
from src.core.ports import Embedder, LLMClient
from src.core.schemas import FitAnalysis
from src.db.models import Job, Match, Profile
from src.matching.prompts import FIT_ANALYSIS_SYSTEM, fit_analysis_prompt

logger = logging.getLogger(__name__)

EMBED_BATCH_SIZE = 32


def embed_missing_jobs(db: Session, embedder: Embedder) -> int:
    jobs = db.query(Job).filter(Job.embedding.is_(None)).all()
    embedded = 0
    for i in range(0, len(jobs), EMBED_BATCH_SIZE):
        batch = jobs[i : i + EMBED_BATCH_SIZE]
        vectors = embedder.embed([job.description_text for job in batch])
        for job, vector in zip(batch, vectors, strict=True):
            job.embedding = vector
            embedded += 1
        db.commit()
    return embedded


def top_matches_for_profile(db: Session, profile: Profile, top_k: int) -> list[tuple[Job, float]]:
    distance = Job.embedding.cosine_distance(profile.embedding)
    rows = (
        db.query(Job, distance.label("distance"))
        .filter(Job.embedding.is_not(None))
        .filter(Job.language == profile.language)
        .order_by(distance)
        .limit(top_k)
        .all()
    )
    return [(job, 1.0 - dist) for job, dist in rows]


def score_profile(db: Session, llm: LLMClient, settings: Settings, profile: Profile) -> list[Match]:
    new_matches: list[Match] = []

    for job, similarity in top_matches_for_profile(db, profile, settings.match_top_k):
        existing = (
            db.query(Match)
            .filter(Match.job_id == job.id, Match.profile_id == profile.id)
            .one_or_none()
        )
        if existing is not None:
            continue  # already scored in a previous run

        try:
            raw = llm.complete_json(
                system=FIT_ANALYSIS_SYSTEM,
                prompt=fit_analysis_prompt(profile.structured_json, job),
                model=settings.llm_model_generation,
            )
            fit = FitAnalysis.model_validate(raw)
        except Exception:
            logger.exception(
                "Fit analysis failed for job=%s profile=%s, skipping", job.id, profile.id
            )
            continue

        if fit.fit_score < settings.match_min_score or not fit.recommend:
            continue

        match = Match(
            job_id=job.id,
            profile_id=profile.id,
            similarity_score=similarity,
            llm_fit_score=fit.fit_score,
            llm_fit_rationale=fit.rationale,
            matched_skills=fit.matched_skills,
            gaps=fit.gaps,
            status="pending_review",
        )
        db.add(match)
        db.commit()
        new_matches.append(match)

    return new_matches
