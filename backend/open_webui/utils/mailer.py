"""Outbound email delivery for transactional messages.

Templates live in ``backend/open_webui/templates/email/`` and extend
``base.html`` (branded layout). The HazarusGPT logo is embedded inline as a
CID attachment so it renders without a publicly hosted image URL.
"""

from __future__ import annotations

import asyncio
import html as html_lib
import logging
import re
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from open_webui.config import WEBUI_URL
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

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / 'templates' / 'email'
_jinja = Environment(
    loader=FileSystemLoader(str(TEMPLATE_DIR)),
    autoescape=select_autoescape(['html']),
)

_TAG_RE = re.compile(r'<[^>]+>')


def _logo_bytes() -> bytes | None:
    try:
        return (TEMPLATE_DIR / 'logo.png').read_bytes()
    except OSError:
        log.warning('Email logo asset missing at %s', TEMPLATE_DIR / 'logo.png')
        return None


def _html_to_text(markup: str) -> str:
    text = _TAG_RE.sub(' ', markup)
    text = html_lib.unescape(text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n+', '\n\n', text)
    return text.strip()


def _base_context(app_name: str) -> dict:
    return {
        'app_name': app_name,
        'app_url': (WEBUI_URL or '').rstrip('/'),
        'logo_cid': 'hazarus-logo',
        'year': datetime.now(timezone.utc).year,
    }


def _render(template: str, context: dict) -> tuple[str, str, str]:
    """Return (subject, html, text) for a template."""
    spec = _SPECS[template]
    ctx = {**_base_context(context.pop('app_name')), **context}
    subject = spec['subject'].format(app_name=ctx['app_name'])
    ctx.setdefault('subject', subject)
    ctx.setdefault('title', spec['title'])
    ctx.setdefault('preview_text', spec['preview_text'])
    if spec.get('cta_text'):
        ctx.setdefault('cta_text', spec['cta_text'])
    html_out = _jinja.get_template(f'{template}.html').render(**ctx)
    return subject, html_out, _html_to_text(html_out)


_SPECS = {
    'password_reset': {
        'subject': 'Reset your {app_name} password',
        'title': 'Reset your password',
        'preview_text': 'Choose a new password for your account.',
    },
    'welcome': {
        'subject': 'Welcome to {app_name}',
        'title': 'Welcome aboard',
        'preview_text': 'Your account is ready — sign in to get started.',
        'cta_text': 'Sign in',
    },
    'pending_approval': {
        'subject': 'Your {app_name} account is pending approval',
        'title': 'Account pending approval',
        'preview_text': 'An administrator will review your account shortly.',
    },
    'pending_approval_admin': {
        'subject': 'New user awaiting approval on {app_name}',
        'title': 'New user awaiting approval',
        'preview_text': 'A new user registered and is waiting for review.',
        'cta_text': 'Review users',
    },
    'account_approved': {
        'subject': 'Your {app_name} account is approved',
        'title': 'You\u2019re approved',
        'preview_text': 'Your account is active — sign in to get started.',
        'cta_text': 'Sign in',
    },
    'password_changed': {
        'subject': 'Your {app_name} password was changed',
        'title': 'Password changed',
        'preview_text': 'Your password was just updated.',
    },
    'new_signin': {
        'subject': 'New sign-in to your {app_name} account',
        'title': 'New sign-in detected',
        'preview_text': 'A new sign-in to your account was detected.',
    },
    'email_verification': {
        'subject': 'Verify your email for {app_name}',
        'title': 'Verify your email',
        'preview_text': 'Confirm this email address belongs to you.',
        'cta_text': 'Verify email',
    },
}


def smtp_configured() -> bool:
    return bool(SMTP_HOST)


def _send_message_sync(message: EmailMessage) -> None:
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


def _build_mime(to: str, subject: str, text: str, html: str) -> EmailMessage:
    msg = MIMEMultipart('related')
    msg['From'] = SMTP_FROM
    msg['To'] = to
    msg['Subject'] = subject
    msg.preamble = 'This is a multi-part message in MIME format.'

    alt = MIMEMultipart('alternative')
    alt.attach(MIMEText(text, 'plain', 'utf-8'))
    alt.attach(MIMEText(html, 'html', 'utf-8'))
    msg.attach(alt)

    logo = _logo_bytes()
    if logo:
        img = MIMEImage(logo, _subtype='png')
        img.add_header('Content-ID', '<hazarus-logo>')
        img.add_header('Content-Disposition', 'inline', filename='logo.png')
        msg.attach(img)

    return msg


async def _deliver(to: str, subject: str, text: str, html: str) -> bool:
    if not smtp_configured():
        log.warning('SMTP not configured; email "%s" for %s not sent', subject, to)
        return False
    try:
        message = _build_mime(to, subject, text, html)
        await asyncio.to_thread(_send_message_sync, message)
        return True
    except Exception:
        log.exception('Failed to send email "%s" to %s', subject, to)
        return False


async def send_templated_email(to: str, template: str, **context) -> bool:
    """Render and send a named template. Context must include app_name."""
    try:
        subject, html_out, text = _render(template, context)
    except Exception:
        log.exception('Failed to render email template %s', template)
        return False
    return await _deliver(to, subject, text, html_out)


async def send_password_reset_email(to: str, reset_url: str, app_name: str, name: str = '') -> bool:
    """Send a password reset link. Returns True if handed to an SMTP server.

    When SMTP is not configured the link is logged and, outside production,
    surfaced to the caller so local development still works end-to-end.
    """
    if smtp_configured():
        return await send_templated_email(
            to,
            'password_reset',
            app_name=app_name,
            name=name or 'there',
            cta_url=reset_url,
            cta_text='Choose a new password',
        )

    subject = f'Reset your {app_name} password'
    body = (
        f'Hi,\n\n'
        f'A password reset was requested for your {app_name} account.\n'
        f'Open this link within the next hour to choose a new password:\n\n'
        f'{reset_url}\n\n'
        f'If you did not request this, you can ignore this email.\n'
    )
    log.warning('SMTP not configured; password reset link for %s: %s', to, reset_url)
    # Preserve the old dev behaviour: caller inspects the log/response for the link.
    return False


def dev_reset_url_allowed() -> bool:
    """Whether the API may return the reset link directly (no SMTP configured)."""
    return not smtp_configured() and ENV.lower() != 'production'
