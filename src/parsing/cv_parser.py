import logging

import pdfplumber
from pydantic import ValidationError

from src.core.ports import LLMClient
from src.core.schemas import CVProfile
from src.parsing.prompts import CV_PARSING_RETRY_SUFFIX, CV_PARSING_SYSTEM, cv_parsing_prompt

logger = logging.getLogger(__name__)

MIN_TEXT_LAYER_CHARS = 50


def extract_text(pdf_path: str) -> str:
    text_parts: list[str] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            text_parts.append(page_text)
    text = "\n".join(text_parts).strip()

    if len(text) >= MIN_TEXT_LAYER_CHARS:
        return text

    logger.info("No text layer found in %s, falling back to OCR", pdf_path)
    return _extract_text_ocr(pdf_path)


def _extract_text_ocr(pdf_path: str) -> str:
    import pytesseract
    from pdf2image import convert_from_path

    images = convert_from_path(pdf_path)
    return "\n".join(pytesseract.image_to_string(image, lang="spa+eng") for image in images).strip()


def parse_cv(pdf_path: str, llm: LLMClient, model: str) -> tuple[str, CVProfile]:
    raw_text = extract_text(pdf_path)
    if not raw_text:
        raise ValueError(f"Could not extract any text from {pdf_path}")

    prompt = cv_parsing_prompt(raw_text)
    for attempt in range(2):
        raw_json = llm.complete_json(system=CV_PARSING_SYSTEM, prompt=prompt, model=model)
        try:
            return raw_text, CVProfile.model_validate(raw_json)
        except ValidationError as exc:
            logger.warning("CV parsing validation failed on attempt %d: %s", attempt + 1, exc)
            prompt = cv_parsing_prompt(raw_text) + CV_PARSING_RETRY_SUFFIX

    raise ValueError(f"LLM failed to produce a valid CVProfile for {pdf_path} after 2 attempts")
