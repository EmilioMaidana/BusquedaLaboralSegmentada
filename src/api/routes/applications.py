import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.api.schemas import ApplicationOut, ApplicationUpdateRequest
from src.config import settings
from src.db.models import Application, Draft, Event
from src.db.session import get_db
from src.delivery.factory import get_mailer

router = APIRouter(prefix="/applications", tags=["applications"])


def _to_out(app: Application) -> ApplicationOut:
    return ApplicationOut(
        id=app.id,
        match_id=app.match_id,
        channel=app.channel,
        status=app.status,
        apply_url=app.apply_url,
        sent_at=app.sent_at,
        follow_up_at=app.follow_up_at,
        notes=app.notes,
        job_title=app.match.job.title,
        company_name=app.match.job.company.name,
        profile_name=app.match.profile.name,
    )


@router.get("", response_model=list[ApplicationOut])
def list_applications(status: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Application)
    if status:
        query = query.filter(Application.status == status)
    applications = query.order_by(Application.created_at.desc()).all()
    return [_to_out(a) for a in applications]


@router.post("/{application_id}/send-email")
def send_email(application_id: uuid.UUID, db: Session = Depends(get_db)):
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")
    if application.channel != "email":
        raise HTTPException(status_code=400, detail="Application channel is not 'email'")
    if application.status != "approved":
        raise HTTPException(status_code=400, detail="Only approved applications can be sent")
    if not settings.test_recipient_email:
        raise HTTPException(
            status_code=500, detail="TEST_RECIPIENT_EMAIL is not configured in .env"
        )

    match = application.match
    draft = (
        db.query(Draft)
        .filter(Draft.match_id == match.id, Draft.approved_at.is_not(None))
        .order_by(Draft.created_at.desc())
        .first()
    )
    if draft is None:
        raise HTTPException(status_code=400, detail="No approved draft found for this application")

    mailer = get_mailer(settings)
    message_id = mailer.send(
        to=settings.test_recipient_email,
        subject=draft.subject or f"Application — {match.job.title}",
        body=draft.edited_body or draft.body,
        attachment_path=match.profile.cv_file_path,
    )

    application.status = "sent"
    application.sent_at = datetime.now(UTC)
    db.add(
        Event(
            application_id=application.id,
            event_type="email_sent",
            payload={"gmail_message_id": message_id, "to": settings.test_recipient_email},
        )
    )
    db.commit()
    return {"status": "sent", "gmail_message_id": message_id}


@router.post("/{application_id}/prepare-formfill")
def prepare_formfill(application_id: uuid.UUID, db: Session = Depends(get_db)):
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")
    if application.status not in ("approved", "sent"):
        raise HTTPException(status_code=400, detail="Approve the application first")

    # The API runs headless inside Docker and has no display, so it can't open a
    # real, visible browser window itself (that's the whole point of "asistido").
    # Instead it hands back the exact command to run on your host, where
    # Playwright can launch a window you actually see and control.
    command = (
        "DATABASE_URL=postgresql+psycopg://jobcopilot:jobcopilot@localhost:5432/jobcopilot "
        f"python -m src.delivery.formfill {application.id}"
    )
    return {
        "apply_url": application.match.job.apply_url,
        "command": command,
        "note": "Corré este comando en tu terminal local (no en Docker) para abrir un navegador "
        "real.",
    }


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: uuid.UUID, body: ApplicationUpdateRequest, db: Session = Depends(get_db)
):
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    if body.status is not None:
        application.status = body.status
    if body.notes is not None:
        application.notes = body.notes
    if body.follow_up_at is not None:
        application.follow_up_at = body.follow_up_at

    db.commit()
    return _to_out(application)
