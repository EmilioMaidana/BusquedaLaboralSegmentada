import html
import logging
from datetime import datetime

from src.core.ports import ATSSource
from src.core.schemas import JobPosting
from src.sources.base import compute_content_hash, detect_language, html_to_text, http_get_json

logger = logging.getLogger(__name__)

BASE_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"


def _remote_type(location: str | None) -> str:
    if not location:
        return "unknown"
    if "remote" in location.lower():
        return "remote"
    return "unknown"


class GreenhouseSource(ATSSource):
    def fetch_jobs(self, company_token: str, company_name: str) -> list[JobPosting]:
        data = http_get_json(BASE_URL.format(token=company_token), params={"content": "true"})
        postings: list[JobPosting] = []

        for job in data.get("jobs", []):
            # Greenhouse double-encodes HTML entities in `content`: JSON already
            # decodes & -> "&", leaving literal "&lt;div&gt;..." that still
            # needs one html.unescape() pass to become real markup.
            description_html = html.unescape(job.get("content") or "")
            description_text = html_to_text(description_html)
            location = (job.get("location") or {}).get("name")
            departments = job.get("departments") or []
            department = departments[0]["name"] if departments else None

            posted_at = None
            if job.get("updated_at"):
                try:
                    posted_at = datetime.fromisoformat(job["updated_at"])
                except ValueError:
                    posted_at = None

            postings.append(
                JobPosting(
                    ats="greenhouse",
                    company_token=company_token,
                    company_name=company_name,
                    external_id=str(job["id"]),
                    title=job["title"],
                    location=location,
                    remote_type=_remote_type(location),
                    department=department,
                    employment_type=None,
                    description_text=description_text,
                    description_html=description_html,
                    apply_url=job["absolute_url"],
                    job_url=job["absolute_url"],
                    salary_text=None,
                    posted_at=posted_at,
                    language=detect_language(description_text),
                    content_hash=compute_content_hash(job["title"], description_text),
                )
            )

        return postings
