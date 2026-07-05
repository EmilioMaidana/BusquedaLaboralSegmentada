import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.schemas import ApproveRequest, DraftOut, MatchDetail, MatchListItem, ProfileOut
from src.db.models import Application, Draft, Job, Match, Profile
from src.db.session import get_db

router = APIRouter(prefix="/matches", tags=["matches"])


def _to_list_item(match: Match) -> MatchListItem:
    return MatchListItem(
        id=match.id,
        job_title=match.job.title,
        company_name=match.job.company.name,
        location=match.job.location,
        remote_type=match.job.remote_type,
        language=match.job.language,
        llm_fit_score=match.llm_fit_score,
        similarity_score=match.similarity_score,
        profile_name=match.profile.name,
        status=match.status,
    )


@router.get("", response_model=list[MatchListItem])
def list_matches(status: str = "pending_review", db: Session = Depends(get_db)):
    matches = (
        db.query(Match)
        .join(Job)
        .filter(Match.status == status)
        .order_by(Match.llm_fit_score.desc().nulls_last())
        .all()
    )
    return [_to_list_item(m) for m in matches]


@router.get("/{match_id}", response_model=MatchDetail)
def get_match(match_id: uuid.UUID, db: Session = Depends(get_db)):
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")

    draft = (
        db.query(Draft).filter(Draft.match_id == match.id).order_by(Draft.created_at.desc()).first()
    )

    return MatchDetail(
        **_to_list_item(match).model_dump(),
        job_url=match.job.job_url,
        apply_url=match.job.apply_url,
        department=match.job.department,
        description_text=match.job.description_text,
        llm_fit_rationale=match.llm_fit_rationale,
        matched_skills=match.matched_skills,
        gaps=match.gaps,
        profile=ProfileOut.model_validate(match.profile),
        draft=DraftOut.model_validate(draft) if draft else None,
    )


@router.post("/{match_id}/approve", response_model=MatchDetail)
def approve_match(match_id: uuid.UUID, body: ApproveRequest, db: Session = Depends(get_db)):
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")

    profile = db.get(Profile, body.profile_id)
    if profile is None:
        raise HTTPException(status_code=400, detail="profile_id does not exist")

    draft = (
        db.query(Draft).filter(Draft.match_id == match.id).order_by(Draft.created_at.desc()).first()
    )
    if draft is None:
        raise HTTPException(status_code=400, detail="Match has no draft to approve")

    from datetime import UTC, datetime

    draft.subject = body.subject
    draft.edited_body = body.edited_body
    draft.approved_at = datetime.now(UTC)
    match.status = "approved"

    application = db.query(Application).filter(Application.match_id == match.id).one_or_none()
    if application is None:
        application = Application(
            match_id=match.id, channel=draft.channel, apply_url=match.job.apply_url
        )
        db.add(application)
    application.status = "approved"

    db.commit()
    return get_match(match_id, db)


@router.post("/{match_id}/reject", response_model=MatchListItem)
def reject_match(match_id: uuid.UUID, db: Session = Depends(get_db)):
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")
    match.status = "rejected"
    db.commit()
    return _to_list_item(match)


@router.post("/{match_id}/skip", response_model=MatchListItem)
def skip_match(match_id: uuid.UUID, db: Session = Depends(get_db)):
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")
    match.status = "skipped"
    db.commit()
    return _to_list_item(match)
