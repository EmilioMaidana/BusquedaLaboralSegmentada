import base64
import logging
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from src.core.ports import Mailer

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


class GmailMailer(Mailer):
    """Mailer adapter for the Gmail API. Only ever sends drafts a human already
    approved via the review UI — never called on a schedule or automatically."""

    def __init__(self, token_path: str) -> None:
        token_file = Path(token_path)
        if not token_file.exists():
            raise RuntimeError(
                f"No Gmail token found at {token_path}. Run "
                "`python -m src.pipeline.gmail_auth` once to authorize this app."
            )

        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token_file.write_text(creds.to_json())
        if not creds.valid:
            raise RuntimeError(
                f"Gmail credentials at {token_path} are invalid/expired. Re-run "
                "`python -m src.pipeline.gmail_auth`."
            )

        self._service = build("gmail", "v1", credentials=creds)

    def send(self, *, to: str, subject: str, body: str, attachment_path: str) -> str:
        message = MIMEMultipart()
        message["to"] = to
        message["subject"] = subject
        message.attach(MIMEText(body))

        cv_path = Path(attachment_path)
        with cv_path.open("rb") as f:
            part = MIMEApplication(f.read(), _subtype="pdf")
        part.add_header("Content-Disposition", "attachment", filename=cv_path.name)
        message.attach(part)

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        sent = self._service.users().messages().send(userId="me", body={"raw": raw}).execute()
        logger.info("Sent email to %s, gmail message id=%s", to, sent["id"])
        return sent["id"]
