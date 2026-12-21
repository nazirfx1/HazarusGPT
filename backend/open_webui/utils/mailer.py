"""Outbound email delivery for transactional messages (password reset)."""

from __future__ import annotations

import asyncio
import logging
import smtplib
from email.message import EmailMessage

from open_webui.env import (
    ENV,
    SMTP_FROM,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_TLS,
    SMTP_USER,
)

log = logging.getLogger(__name__)


def smtp_configured() -> bool:
    return bool(SMTP_HOST)


def _send_email_sync(to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message['From'] = SMTP_FROM
    message['To'] = to
    message['Subject'] = subject
    message.set_content(body)

    if SMTP_TLS == 'ssl':
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            if SMTP_USER:
                server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(message)
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.ehlo()
            if SMTP_TLS == 'starttls':
                server.starttls()
                server.ehlo()
            if SMTP_USER:
                server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(message)


async def send_password_reset_email(to: str, reset_url: str, app_name: str) -> bool:
    """Send a password reset link. Returns True if handed to an SMTP server.

    When SMTP is not configured the link is logged and, outside production,
    surfaced to the caller so local development still works end-to-end.
    """
    subject = f'Reset your {app_name} password'
    body = (
        f'Hi,\n\n'
        f'A password reset was requested for your {app_name} account.\n'
        f'Open this link within the next hour to choose a new password:\n\n'
        f'{reset_url}\n\n'
        f'If you did not request this, you can ignore this email.\n'
    )

    if smtp_configured():
        try:
            await asyncio.to_thread(_send_email_sync, to, subject, body)
            return True
        except Exception:
            log.exception('Failed to send password reset email to %s', to)
            return False

    log.warning('SMTP not configured; password reset link for %s: %s', to, reset_url)
    return False


def dev_reset_url_allowed() -> bool:
    """Whether the API may return the reset link directly (no SMTP configured)."""
    return not smtp_configured() and ENV.lower() != 'production'
