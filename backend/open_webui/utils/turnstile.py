"""Cloudflare Turnstile verification for signin/signup bot protection."""

import aiohttp
from loguru import logger

from open_webui.env import TURNSTILE_SECRET_KEY

TURNSTILE_VERIFY_URL = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'
_VERIFY_TIMEOUT = aiohttp.ClientTimeout(total=10)


def turnstile_enabled() -> bool:
    return bool(TURNSTILE_SECRET_KEY)


async def verify_turnstile_token(token: str | None, remote_ip: str | None = None) -> bool:
    """Verify a Turnstile token server-side. Returns True when disabled."""
    if not TURNSTILE_SECRET_KEY:
        return True
    if not token:
        return False

    data = {'secret': TURNSTILE_SECRET_KEY, 'response': token}
    if remote_ip:
        data['remoteip'] = remote_ip

    try:
        async with aiohttp.ClientSession(timeout=_VERIFY_TIMEOUT) as session:
            async with session.post(TURNSTILE_VERIFY_URL, data=data) as r:
                result = await r.json()
        if not result.get('success'):
            logger.warning(f'Turnstile verification failed: {result.get("error-codes")}')
        return bool(result.get('success'))
    except Exception as e:
        logger.error(f'Turnstile verification error: {e}')
        return False
