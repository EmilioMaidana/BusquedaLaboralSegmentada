"""Interfaces (ports) that adapters implement. Keeps the domain decoupled from
specific ATS APIs, LLM providers, embedding providers, and mail transports."""

from abc import ABC, abstractmethod
from typing import Any

from src.core.schemas import JobPosting


class ATSSource(ABC):
    """Fetches and normalizes job postings from one ATS provider."""

    @abstractmethod
    def fetch_jobs(self, company_token: str, company_name: str) -> list[JobPosting]: ...


class LLMClient(ABC):
    """Chat/completion client used for CV parsing, fit scoring, and generation."""

    @abstractmethod
    def complete_json(self, *, system: str, prompt: str, model: str) -> dict[str, Any]:
        """Return a parsed JSON object from the model's response."""
        ...

    @abstractmethod
    def complete_text(self, *, system: str, prompt: str, model: str) -> str:
        """Return a plain-text completion."""
        ...


class Embedder(ABC):
    """Produces vector embeddings for a batch of texts."""

    @property
    @abstractmethod
    def dimension(self) -> int: ...

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class Mailer(ABC):
    """Sends approved drafts as email with the correct CV attached."""

    @abstractmethod
    def send(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        attachment_path: str,
    ) -> str:
        """Send the email and return the provider message id."""
        ...
