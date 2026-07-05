"""CLI: fetch job postings for every company in data/companies.yaml and upsert into `jobs`."""

import logging
import time
from pathlib import Path

import typer
import yaml

from src.config import settings
from src.core.ports import ATSSource
from src.db.models import Company, Job
from src.db.session import SessionLocal
from src.sources.ashby import AshbySource
from src.sources.greenhouse import GreenhouseSource
from src.sources.lever import LeverSource

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

app = typer.Typer()

COMPANIES_FILE = Path("data/companies.yaml")

ADAPTERS: dict[str, ATSSource] = {
    "greenhouse": GreenhouseSource(),
    "lever": LeverSource(),
    "ashby": AshbySource(),
}


def _get_or_create_company(db, name: str, ats_type: str, token: str) -> Company:
    company = (
        db.query(Company)
        .filter(Company.ats_type == ats_type, Company.ats_token == token)
        .one_or_none()
    )
    if company is None:
        company = Company(name=name, ats_type=ats_type, ats_token=token, active=True)
        db.add(company)
        db.flush()
    return company


@app.command()
def fetch() -> None:
    companies_config = yaml.safe_load(COMPANIES_FILE.read_text(encoding="utf-8")) or []
    db = SessionLocal()

    created = updated = unchanged = 0
    failed_companies: list[str] = []

    try:
        for entry in companies_config:
            name, ats_type, token = entry["name"], entry["ats"], entry["token"]
            adapter = ADAPTERS.get(ats_type)
            if adapter is None:
                logger.warning("Unknown ats_type '%s' for company '%s', skipping", ats_type, name)
                continue

            company = _get_or_create_company(db, name, ats_type, token)
            if not company.active:
                logger.info("Skipping inactive company '%s'", name)
                continue

            logger.info("Fetching %s (%s/%s)...", name, ats_type, token)
            try:
                postings = adapter.fetch_jobs(token, name)
            except Exception:
                logger.exception("Failed to fetch jobs for company '%s', skipping", name)
                failed_companies.append(name)
                continue

            for posting in postings:
                existing = (
                    db.query(Job)
                    .filter(Job.ats_type == posting.ats, Job.external_id == posting.external_id)
                    .one_or_none()
                )
                if existing is None:
                    db.add(
                        Job(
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
                    )
                    created += 1
                elif existing.content_hash != posting.content_hash:
                    existing.title = posting.title
                    existing.location = posting.location
                    existing.remote_type = posting.remote_type
                    existing.department = posting.department
                    existing.employment_type = posting.employment_type
                    existing.description_text = posting.description_text
                    existing.description_html = posting.description_html
                    existing.apply_url = posting.apply_url
                    existing.job_url = posting.job_url
                    existing.salary_text = posting.salary_text
                    existing.posted_at = posting.posted_at
                    existing.language = posting.language
                    existing.content_hash = posting.content_hash
                    updated += 1
                else:
                    unchanged += 1

            db.commit()
            time.sleep(settings.fetch_delay_seconds)
    finally:
        db.close()

    logger.info(
        "Done. created=%d updated=%d unchanged=%d failed_companies=%s",
        created,
        updated,
        unchanged,
        failed_companies,
    )


if __name__ == "__main__":
    app()
