import logging

from sqlalchemy.orm import Session

from src.config import Settings
from src.core.ports import LLMClient
from src.core.schemas import DraftContent
from src.db.models import Draft, Match
from src.generation.prompts import GENERATION_SYSTEM, generation_prompt

logger = logging.getLogger(__name__)


def generate_drafts_for_matches(
    db: Session, llm: LLMClient, settings: Settings, matches: list[Match]
) -> int:
    created = 0

    for match in matches:
        existing = db.query(Draft).filter(Draft.match_id == match.id).one_or_none()
        if existing is not None:
            continue

        job = match.job
        profile = match.profile

        try:
            raw = llm.complete_json(
                system=GENERATION_SYSTEM,
                prompt=generation_prompt(
                    profile.structured_json,
                    job,
                    match.llm_fit_rationale or "",
                    match.matched_skills or [],
                ),
                model=settings.llm_model_generation,
            )
            content = DraftContent.model_validate(raw)
        except Exception:
            logger.exception("Draft generation failed for match=%s, skipping", match.id)
            continue

        db.add(
            Draft(
                match_id=match.id,
                channel="email",
                subject=content.subject,
                body=content.body,
                language=content.language,
                model_used=settings.llm_model_generation,
            )
        )
        db.commit()
        created += 1

    return created
