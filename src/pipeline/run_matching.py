"""CLI: embed pending jobs, score profile x job fit, and generate drafts for recommended matches."""

import logging

import typer

from src.config import settings
from src.db.models import Draft, Match, Profile
from src.db.session import SessionLocal
from src.generation.writer import generate_drafts_for_matches
from src.llm.factory import get_llm_client
from src.matching.embedder import get_embedder
from src.matching.scorer import embed_missing_jobs, score_profile

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

app = typer.Typer()


@app.command()
def run() -> None:
    llm = get_llm_client(settings)
    embedder = get_embedder(settings)
    db = SessionLocal()

    try:
        embedded = embed_missing_jobs(db, embedder)
        logger.info("Embedded %d new jobs", embedded)

        profiles = db.query(Profile).all()
        if not profiles:
            logger.warning("No profiles found. Run ingest-cvs first.")
            raise typer.Exit(code=1)

        total_matches = 0
        for profile in profiles:
            new_matches = score_profile(db, llm, settings, profile)
            total_matches += len(new_matches)
            logger.info("Profile '%s': %d new recommended matches", profile.name, len(new_matches))

        # Generate drafts for every pending match still missing one, not just matches
        # created in this run, so a failed generation gets retried on the next run.
        matches_missing_drafts = (
            db.query(Match)
            .outerjoin(Draft, Draft.match_id == Match.id)
            .filter(Match.status == "pending_review", Draft.id.is_(None))
            .all()
        )
        total_drafts = generate_drafts_for_matches(db, llm, settings, matches_missing_drafts)

        logger.info("Done. new_matches=%d drafts_generated=%d", total_matches, total_drafts)
    finally:
        db.close()


if __name__ == "__main__":
    app()
