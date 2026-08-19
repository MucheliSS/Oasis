"""Browser WebSocket origin validation for Pechu AI."""

from urllib.parse import urlsplit

from fastapi import WebSocket
from loguru import logger

from app.config import settings


_LOCAL_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}


def origin_is_allowed(
    origin: str | None,
    allowed_origins: list[str],
    *,
    debug: bool = False,
) -> bool:
    """Return whether a browser Origin is an exact configured HTTPS origin."""
    if not origin:
        return False

    normalized = origin.strip().rstrip("/")
    candidates = {item.strip().rstrip("/") for item in allowed_origins if item.strip()}
    if debug:
        candidates.update(_LOCAL_ORIGINS)

    try:
        parsed = urlsplit(normalized)
    except ValueError:
        return False

    if parsed.scheme not in ({"http", "https"} if debug else {"https"}):
        return False
    if not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
        return False
    return normalized in candidates


async def require_browser_websocket_origin(websocket: WebSocket) -> bool:
    """Reject browser WebSocket upgrades whose Origin is not allow-listed."""
    origin = websocket.headers.get("origin")
    if origin_is_allowed(origin, settings.cors_origin_list, debug=settings.debug):
        return True

    logger.warning("Rejected WebSocket origin: {}", origin or "<missing>")
    await websocket.close(code=4403, reason="Origin not allowed")
    return False
