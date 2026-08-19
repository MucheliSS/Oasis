"""
Pechu AI — Simple JWT-based authentication.

Provides a basic security layer that can be toggled via environment variables:
  AUTH_ENABLED=true
  AUTH_USERNAME=admin
  AUTH_PASSWORD=your-password

When AUTH_ENABLED is false (default), all routes are accessible without login.
"""

import time

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import settings

# JWT settings
_JWT_ALGORITHM = "HS256"
_JWT_EXPIRY_HOURS = 24
_DEFAULT_TOKEN_EXPIRY_SECONDS = _JWT_EXPIRY_HOURS * 3600

_security = HTTPBearer(auto_error=False)


def create_token(
    username: str,
    *,
    expires_seconds: int = _DEFAULT_TOKEN_EXPIRY_SECONDS,
    purpose: str = "session",
) -> str:
    """Create a signed JWT token for the given username."""
    payload = {
        "sub": username,
        "purpose": purpose,
        "iat": int(time.time()),
        "exp": int(time.time()) + expires_seconds,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=_JWT_ALGORITHM)


def verify_token(token: str, *, expected_purpose: str | None = None) -> dict | None:
    """Verify and decode a JWT token. Returns the payload or None."""
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[_JWT_ALGORITHM]
        )
        if expected_purpose and payload.get("purpose") != expected_purpose:
            return None
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


async def require_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(_security),
) -> dict | None:
    """
    FastAPI dependency that enforces authentication when AUTH_ENABLED is true.

    When auth is disabled, returns None (all requests pass).
    When auth is enabled, validates the JWT Bearer token.
    """
    if not settings.auth_enabled:
        return None  # Auth disabled — allow all

    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_token(
        credentials.credentials,
        expected_purpose="session",
    )
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload
