"""High-level transactional email notifications.

Thin wrappers around the templated mailer used by auth/user lifecycle
hooks (signup, OAuth, password changes, sign-in alerts, approvals,
email verification). All functions are safe to await or schedule as a
background task — delivery failures are logged, never raised.
"""

from __future__ import annotations

import asyncio
import logging

from open_webui.config import WEBUI_URL
from open_webui.env import WEBUI_NAME
from open_webui.models.users import UserModel, Users
from open_webui.utils.mailer import send_templated_email

log = logging.getLogger(__name__)


def _app_url() -> str:
    return (WEBUI_URL or '').rstrip('/')


def _app_name() -> str:
    return WEBUI_NAME


async def _deliver(to: str, template: str, **context) -> None:
    """Send a templated email; never raises."""
    if not to:
        return
    try:
        await send_templated_email(to, template, app_name=_app_name(), **context)
    except Exception:
        log.exception('Failed to send %s email to %s', template, to)


def _schedule(coro) -> None:
    """Fire-and-forget a notification coroutine."""
    try:
        asyncio.get_running_loop().create_task(coro)
    except RuntimeError:
        log.debug('No running loop; email notification skipped')


async def notify_welcome(user: UserModel) -> None:
    await _deliver(
        user.email,
        'welcome',
        name=user.name or 'there',
        cta_url=f'{_app_url()}/auth' if _app_url() else None,
    )


async def notify_pending_approval(user: UserModel) -> None:
    """Tell the new user their account awaits review, and alert all admins."""
    await _deliver(user.email, 'pending_approval', name=user.name or 'there', email=user.email)

    try:
        admins = await Users.get_users(filter={'roles': ['admin'], 'archived': False}, limit=None)
        admin_url = f'{_app_url()}/admin/users' if _app_url() else None
        for admin in admins.get('users', []):
            if admin.id != user.id:
                _schedule(
                    _deliver(
                        admin.email,
                        'pending_approval_admin',
                        admin_name=admin.name or 'there',
                        user_name=user.name or user.email,
                        user_email=user.email,
                        cta_url=admin_url,
                    )
                )
    except Exception:
        log.exception('Failed to notify admins of pending user %s', user.id)


async def notify_account_approved(user: UserModel) -> None:
    await _deliver(
        user.email,
        'account_approved',
        name=user.name or 'there',
        cta_url=f'{_app_url()}/auth' if _app_url() else None,
    )


async def notify_password_changed(user: UserModel) -> None:
    await _deliver(user.email, 'password_changed', name=user.name or 'there')


async def notify_new_signin(user: UserModel, request=None) -> None:
    from datetime import datetime, timezone

    client_host = request.client.host if request and request.client else None
    user_agent = request.headers.get('user-agent', '') if request else ''
    await _deliver(
        user.email,
        'new_signin',
        name=user.name or 'there',
        ip_address=client_host,
        user_agent=user_agent[:200] if user_agent else None,
        signed_in_at=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
    )


async def notify_email_verification(user: UserModel, verify_url: str) -> None:
    await _deliver(
        user.email,
        'email_verification',
        name=user.name or 'there',
        cta_url=verify_url,
    )


def schedule_welcome(user: UserModel) -> None:
    _schedule(notify_welcome(user))


def schedule_pending_approval(user: UserModel) -> None:
    _schedule(notify_pending_approval(user))


def schedule_account_approved(user: UserModel) -> None:
    _schedule(notify_account_approved(user))


def schedule_password_changed(user: UserModel) -> None:
    _schedule(notify_password_changed(user))


def schedule_new_signin(user: UserModel, request=None) -> None:
    _schedule(notify_new_signin(user, request))


def schedule_email_verification(user: UserModel, verify_url: str) -> None:
    _schedule(notify_email_verification(user, verify_url))
