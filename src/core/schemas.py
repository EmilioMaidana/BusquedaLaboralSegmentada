from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

# --- CV parsing ---


class Contact(BaseModel):
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    links: list[str] = Field(default_factory=list)


class ExperienceEntry(BaseModel):
    company: str
    role: str
    start: str | None = None
    end: str | None = None
    bullets: list[str] = Field(default_factory=list)


class CVProfile(BaseModel):
    full_name: str
    contact: Contact
    summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    seniority_estimate: str | None = None
    target_roles: list[str] = Field(default_factory=list)


# --- ATS job postings (normalized) ---


class JobPosting(BaseModel):
    ats: Literal["greenhouse", "lever", "ashby"]
    company_token: str
    company_name: str
    external_id: str
    title: str
    location: str | None = None
    remote_type: Literal["remote", "hybrid", "onsite", "unknown"] = "unknown"
    department: str | None = None
    employment_type: str | None = None
    description_text: str
    description_html: str | None = None
    apply_url: str
    job_url: str
    salary_text: str | None = None
    posted_at: datetime | None = None
    language: str | None = None
    content_hash: str


# --- Matching ---


class FitAnalysis(BaseModel):
    fit_score: int = Field(ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    seniority_match: Literal["under", "match", "over"]
    language: str
    recommend: bool
    rationale: str


# --- Generation ---


class DraftContent(BaseModel):
    subject: str
    body: str
    language: str
