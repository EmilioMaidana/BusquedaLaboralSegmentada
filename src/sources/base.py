import hashlib
import logging

import httpx
from bs4 import BeautifulSoup
from langdetect import LangDetectException, detect
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

_client = httpx.Client(timeout=30.0, headers={"User-Agent": "job-copilot/0.1 (personal use)"})


@retry(
    retry=retry_if_exception_type((httpx.HTTPError,)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=15),
)
def http_get_json(url: str, params: dict | None = None) -> dict:
    response = _client.get(url, params=params)
    response.raise_for_status()
    return response.json()


def html_to_text(html: str | None) -> str:
    if not html:
        return ""
    return BeautifulSoup(html, "html.parser").get_text(separator="\n").strip()


def detect_language(text: str) -> str | None:
    sample = text[:1000].strip()
    if len(sample) < 20:
        return None
    try:
        return detect(sample)
    except LangDetectException:
        return None


def compute_content_hash(title: str, description_text: str) -> str:
    payload = f"{title}\n{description_text}".encode()
    return hashlib.sha256(payload).hexdigest()
