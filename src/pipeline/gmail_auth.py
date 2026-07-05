"""CLI: one-time OAuth setup for Gmail delivery.

Run this once (not inside a headless container) after placing your OAuth client
secret at GMAIL_CREDENTIALS_PATH. It prints a Google consent URL — open it in
your browser, approve, and this process catches the redirect and saves the
token to GMAIL_TOKEN_PATH for reuse by the API.
"""

import logging
from pathlib import Path

import typer
from google_auth_oauthlib.flow import InstalledAppFlow

from src.config import settings
from src.delivery.gmail import SCOPES

logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

app = typer.Typer()


@app.command()
def auth(port: int = 8090) -> None:
    flow = InstalledAppFlow.from_client_secrets_file(settings.gmail_credentials_path, SCOPES)
    # bind_addr="0.0.0.0" so Docker's published port can reach the server inside
    # the container; host="localhost" keeps the redirect_uri matching what's
    # authorized for this OAuth client (the browser runs on the host, not here).
    creds = flow.run_local_server(
        host="localhost", bind_addr="0.0.0.0", port=port, open_browser=False
    )

    token_path = Path(settings.gmail_token_path)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json())
    logger.info("Saved Gmail token to %s", token_path)


if __name__ == "__main__":
    app()
