from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError

from app.core.config import settings


# --------------------------------------------------
# PASSWORD HASHING
# --------------------------------------------------

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a plain-text password using Argon2."""

    if not password:
        raise ValueError("Password cannot be empty.")

    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Verify a plain-text password against its stored hash."""

    if not plain_password or not hashed_password:
        return False

    try:
        return password_hash.verify(
            plain_password,
            hashed_password,
        )

    except (HashVerificationError, UnknownHashError):
        return False


# --------------------------------------------------
# JWT ACCESS TOKEN CREATION
# --------------------------------------------------

def create_access_token(
    subject: str | int,
    expires_delta: timedelta | None = None,
) -> str:
    """
    Create a signed JWT access token.

    The subject identifies the authenticated user.
    """

    subject_value = str(subject).strip()

    if not subject_value:
        raise ValueError("Token subject cannot be empty.")

    now = datetime.now(timezone.utc)

    if expires_delta is None:
        expires_delta = timedelta(
            minutes=settings.access_token_expire_minutes
        )

    if expires_delta.total_seconds() <= 0:
        raise ValueError("Token expiration must be positive.")

    expiration = now + expires_delta

    payload = {
        "sub": subject_value,
        "type": "access",
        "iat": now,
        "exp": expiration,
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    return token


# --------------------------------------------------
# JWT ACCESS TOKEN VERIFICATION
# --------------------------------------------------

def decode_access_token(
    token: str,
) -> dict[str, Any]:
    """Decode and verify a JWT access token."""

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={
                "require": ["sub", "iat", "exp"],
            },
        )

    except jwt.InvalidTokenError as exc:
        raise ValueError(
            "Invalid or expired access token."
        ) from exc

    # Ensure this is an access token.
    if payload.get("type") != "access":
        raise ValueError(
            "Invalid access token type."
        )

    # Ensure the subject is valid.
    subject = payload.get("sub")

    if not isinstance(subject, str) or not subject.strip():
        raise ValueError(
            "Invalid access token subject."
        )

    return payload


