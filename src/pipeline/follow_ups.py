"""CLI: flag `sent` applications that got no response after N days for a manual
follow-up. Never sends anything by itself — it only sets `follow_up_at` so a
human can decide what to do next from the tracking board."""

import logging
from datetime import UTC, datetime, timedelta

import typer

from src.config import settings
from src.db.models import Application
from src.db.session import SessionLocal

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

app = typer.Typer()


@app.command()
def run() -> None:
    cutoff = datetime.now(UTC) - timedelta(days=settings.follow_up_after_days)
    db = SessionLocal()

    try:
        candidates = (
            db.query(Application)
            .filter(
                Application.status == "sent",
                Application.sent_at.is_not(None),
                Application.sent_at <= cutoff,
                Application.follow_up_at.is_(None),
            )
            .all()
        )

        for application in candidates:
            application.follow_up_at = datetime.now(UTC)
            logger.info(
                "Flagged application %s (job='%s') for follow-up, sent %d+ days ago",
                application.id,
                application.match.job.title,
                settings.follow_up_after_days,
            )

        db.commit()
        logger.info(
            "Done. %d application(s) flagged for follow-up (threshold: %d days).",
            len(candidates),
            settings.follow_up_after_days,
        )
    finally:
        db.close()


if __name__ == "__main__":
    app()
