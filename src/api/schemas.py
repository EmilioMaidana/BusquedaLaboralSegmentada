import uuid
from datetime import datetime

from pydantic import BaseModel


class ProfileOut(BaseModel):
    id: uuid.UUID
    name: str
    role: str
    language: str

    model_config = {"from_attributes": True}


class DraftOut(BaseModel):
    id: uuid.UUID
    channel: str
    subject: str | None
    body: str
    edited_body: str | None
    language: str
    approved_at: datetime | None

    model_config = {"from_attributes": True}


class MatchListItem(BaseModel):
    id: uuid.UUID
    job_title: str
    company_name: str
    location: str | None
    remote_type: str
    language: str | None
    llm_fit_score: int | None
    similarity_score: float | None
    profile_name: str
    status: str

    model_config = {"from_attributes": True}


class MatchDetail(MatchListItem):
    job_url: str
    apply_url: str
    department: str | None
    description_text: str
    llm_fit_rationale: str | None
    matched_skills: list[str] | None
    gaps: list[str] | None
    profile: ProfileOut
    draft: DraftOut | None


class ApproveRequest(BaseModel):
    subject: str
    edited_body: str
    profile_id: uuid.UUID


class ApplicationOut(BaseModel):
    id: uuid.UUID
    match_id: uuid.UUID
    channel: str
    status: str
    apply_url: str | None
    sent_at: datetime | None
    follow_up_at: datetime | None
    notes: str | None
    job_title: str
    company_name: str
    profile_name: str

    model_config = {"from_attributes": True}


class ApplicationUpdateRequest(BaseModel):
    status: str | None = None
    notes: str | None = None
    follow_up_at: datetime | None = None
