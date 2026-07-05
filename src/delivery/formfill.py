"""Assisted form-fill for ATS application pages (Fase 1).

Run this on your HOST machine, not inside Docker — Playwright needs a real,
visible browser window (`headless=False`) so you can review and submit
yourself. This script never clicks submit/apply on its own; it only prefills
fields it can confidently match and then waits for you to close the window.

Usage (from the project root, with DATABASE_URL pointed at localhost):
    DATABASE_URL=postgresql+psycopg://jobcopilot:jobcopilot@localhost:5432/jobcopilot \
    python -m src.delivery.formfill <application_id>
"""

import logging
import uuid

import typer

from src.db.models import Application
from src.db.session import SessionLocal

logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

app = typer.Typer()

# (field purpose -> candidate label/placeholder/name/id substrings to try, case-insensitive)
FIELD_CANDIDATES: dict[str, list[str]] = {
    "full_name": ["full name", "nombre completo", "name"],
    "first_name": ["first name", "nombre"],
    "last_name": ["last name", "apellido"],
    "email": ["email", "e-mail", "correo"],
    "phone": ["phone", "telefono", "teléfono"],
    "location": ["location", "city", "ubicación", "ciudad"],
}


def _try_fill(page, candidates: list[str], value: str | None) -> bool:
    if not value:
        return False
    for text in candidates:
        for locator in (
            page.get_by_label(text, exact=False),
            page.get_by_placeholder(text, exact=False),
        ):
            try:
                if locator.count() > 0:
                    locator.first.fill(value, timeout=2000)
                    logger.info("Filled field matching '%s'", text)
                    return True
            except Exception:  # noqa: BLE001 - best-effort prefill, skip on any mismatch
                continue
    return False


def _try_upload_cv(page, cv_file_path: str) -> int:
    uploaded = 0
    file_inputs = page.locator("input[type='file']")
    for i in range(file_inputs.count()):
        try:
            file_inputs.nth(i).set_input_files(cv_file_path, timeout=5000)
            uploaded += 1
        except Exception:  # noqa: BLE001
            continue
    return uploaded


def run_formfill(application_id: uuid.UUID) -> None:
    from playwright.sync_api import sync_playwright

    db = SessionLocal()
    try:
        application = db.get(Application, application_id)
        if application is None:
            raise ValueError(f"Application {application_id} not found")
        if application.status not in ("approved", "sent"):
            raise ValueError(
                f"Application status is '{application.status}'. Approve it in the review UI first."
            )

        job = application.match.job
        profile = application.match.profile
        structured = profile.structured_json
        contact = structured.get("contact", {})

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            page = browser.new_page()
            page.goto(job.apply_url)

            _try_fill(page, FIELD_CANDIDATES["full_name"], structured.get("full_name"))
            _try_fill(page, FIELD_CANDIDATES["email"], contact.get("email"))
            _try_fill(page, FIELD_CANDIDATES["phone"], contact.get("phone"))
            _try_fill(page, FIELD_CANDIDATES["location"], contact.get("location"))
            n_uploaded = _try_upload_cv(page, profile.cv_file_path)

            logger.info(
                "Prefill done (best-effort, %d file input(s) uploaded). Revisá todo el "
                "formulario a mano, completá lo que falte, y enviá el formulario vos mismo. "
                "Cerrá la ventana del navegador cuando termines.",
                n_uploaded,
            )
            page.wait_for_event("close", timeout=0)
            browser.close()
    finally:
        db.close()


@app.command()
def formfill(application_id: str) -> None:
    run_formfill(uuid.UUID(application_id))


if __name__ == "__main__":
    app()
