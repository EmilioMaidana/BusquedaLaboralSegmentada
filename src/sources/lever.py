import logging
from datetime import UTC, datetime

from src.core.ports import ATSSource
from src.core.schemas import JobPosting
from src.sources.base import compute_content_hash, detect_language, html_to_text, http_get_json

logger = logging.getLogger(__name__)

BASE_URL = "https://api.lever.co/v0/postings/{token}"

_KNOWN_WORKPLACE_TYPES = {"remote", "hybrid", "onsite"}


class LeverSource(ATSSource):
    def fetch_jobs(self, company_token: str, company_name: str) -> list[JobPosting]:
        data = http_get_json(BASE_URL.format(token=company_token), params={"mode": "json"})
        postings: list[JobPosting] = []

        for job in data:
            categories = job.get("categories") or {}
            description_text = job.get("descriptionPlain") or html_to_text(job.get("description"))
            workplace_type = (job.get("workplaceType") or "").lower()

            posted_at = None
            if job.get("createdAt"):
                posted_at = datetime.fromtimestamp(job["createdAt"] / 1000, tz=UTC)

            postings.append(
                JobPosting(
                    ats="lever",
                    company_token=company_token,
                    company_name=company_name,
                    external_id=job["id"],
                    title=job["text"],
                    location=categories.get("location"),
                    remote_type=(
                        workplace_type if workplace_type in _KNOWN_WORKPLACE_TYPES else "unknown"
                    ),
                    department=categories.get("department") or categories.get("team"),
                    employment_type=categories.get("commitment"),
                    description_text=description_text,
                    description_html=job.get("description"),
                    apply_url=job.get("applyUrl") or job["hostedUrl"],
                    job_url=job["hostedUrl"],
                    salary_text=None,
                    posted_at=posted_at,
                    language=detect_language(description_text),
                    content_hash=compute_content_hash(job["text"], description_text),
                )
            )

        return postings
