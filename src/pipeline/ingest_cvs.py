"""CLI: parse every CV PDF in data/cvs/ and upsert it as a `profiles` row.

Naming convention: cv_{role}_{language}.pdf, e.g. cv_developer_es.pdf
  role: developer | data
  language: es | en
"""

import logging
from pathlib import Path

import typer

from src.config import settings
from src.core.schemas import CVProfile
from src.db.models import Profile
from src.db.session import SessionLocal
from src.llm.factory import get_llm_client
from src.matching.embedder import get_embedder
from src.parsing.cv_parser import parse_cv

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

app = typer.Typer()

VALID_ROLES = {"developer", "data"}
VALID_LANGUAGES = {"es", "en"}
CVS_DIR = Path("data/cvs")


def _parse_filename(path: Path) -> tuple[str, str]:
    stem = path.stem  # cv_developer_es
    parts = stem.split("_")
    if len(parts) != 3 or parts[0] != "cv":
        raise ValueError(f"{path.name} does not follow the cv_{{role}}_{{lang}}.pdf convention")
    _, role, language = parts
    if role not in VALID_ROLES:
        raise ValueError(f"{path.name}: unknown role '{role}', expected one of {VALID_ROLES}")
    if language not in VALID_LANGUAGES:
        raise ValueError(
            f"{path.name}: unknown language '{language}', expected one of {VALID_LANGUAGES}"
        )
    return role, language


def _embedding_text(cv: CVProfile) -> str:
    parts = [cv.summary or "", ", ".join(cv.skills)]
    for exp in cv.experience:
        parts.append(f"{exp.role} at {exp.company}: " + " ".join(exp.bullets))
    return "\n".join(p for p in parts if p)


@app.command()
def ingest() -> None:
    pdf_paths = sorted(CVS_DIR.glob("*.pdf"))
    if not pdf_paths:
        logger.warning("No PDFs found in %s", CVS_DIR)
        raise typer.Exit(code=1)

    llm = get_llm_client(settings)
    embedder = get_embedder(settings)
    db = SessionLocal()

    try:
        for pdf_path in pdf_paths:
            role, language = _parse_filename(pdf_path)
            logger.info("Parsing %s (role=%s, language=%s)", pdf_path.name, role, language)

            raw_text, cv = parse_cv(str(pdf_path), llm, settings.llm_model_parsing)
            embedding = embedder.embed([_embedding_text(cv)])[0]

            name = f"{role}-{language}"
            profile = db.query(Profile).filter(Profile.name == name).one_or_none()
            if profile is None:
                profile = Profile(name=name)
                db.add(profile)

            profile.role = role
            profile.language = language
            profile.raw_text = raw_text
            profile.structured_json = cv.model_dump(mode="json")
            profile.embedding = embedding
            profile.cv_file_path = str(pdf_path)

            db.commit()
            logger.info(
                "Upserted profile '%s': %d skills, %d experience entries",
                name,
                len(cv.skills),
                len(cv.experience),
            )
    finally:
        db.close()


if __name__ == "__main__":
    app()
