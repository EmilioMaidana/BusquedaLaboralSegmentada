from src.config import Settings
from src.core.ports import Mailer
from src.delivery.gmail import GmailMailer


def get_mailer(settings: Settings) -> Mailer:
    return GmailMailer(token_path=settings.gmail_token_path)
