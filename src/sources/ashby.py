import logging
from datetime import datetime

from src.core.ports import ATSSource
from src.core.schemas import JobPosting
from src.sources.base import compute_content_hash, detect_language, html_to_text, http_get_json

logger = logging.getLogger(__name__)

BASE_URL = "https://api.ashbyhq.com/posting-api/job-board/{token}"

_KNOWN_WORKPLACE_TYPES = {"remote", "hybrid", "onsite"}


class AshbySource(ATSSource):
    def fetch_jobs(self, company_token: str, company_name: str) -> list[JobPosting]:
        data = http_get_json(
            BASE_URL.format(token=company_token), params={"includeCompensation": "true"}
        )
        postings: list[JobPosting] = []

        for job in data.get("jobs", []):
            description_text = job.get("descriptionPlain") or html_to_text(
                job.get("descriptionHtml")
            )
            workplace_type = (job.get("workplaceType") or "").lower()

            posted_at = None
            if job.get("publishedAt"):
                try:
                    posted_at = datetime.fromisoformat(job["publishedAt"])
                except ValueError:
                    posted_at = None

            postings.append(
                JobPosting(
                    ats="ashby",
                    company_token=company_token,
                    company_name=company_name,
                    external_id=job["id"],
                    title=job["title"],
                    location=job.get("location"),
                    remote_type=(
                        workplace_type if workplace_type in _KNOWN_WORKPLACE_TYPES else "unknown"
                    ),
                    department=job.get("department") or job.get("team"),
                    employment_type=job.get("employmentType"),
                    description_text=description_text,
                    description_html=job.get("descriptionHtml"),
                    apply_url=job.get("applyUrl") or job["jobUrl"],
                    job_url=job["jobUrl"],
                    salary_text=None,
                    posted_at=posted_at,
                    language=detect_language(description_text),
                    content_hash=compute_content_hash(job["title"], description_text),
                )
            )

        return postings
