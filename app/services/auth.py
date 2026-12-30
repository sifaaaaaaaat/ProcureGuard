from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories import user as user_repository
from app.core.security import (
    hash_password,
    verify_password,
)


# Roles supported by the User model.
VALID_ROLES = {
    "ap_clerk",
    "department_manager",
    "finance_manager",
    "senior_finance",
    "admin",
}


def create_user_account(
    db: Session,
    full_name: str,
    email: str,
    password: str,
    role: str,
) -> User:
    """
    Create a user account with a securely hashed password.

    This function is intended for controlled account provisioning.
    It must not be exposed through unrestricted public registration.
    """

    full_name = full_name.strip()
    email = email.strip().lower()
    role = role.strip().lower()

    if not full_name:
        raise ValueError("Full name cannot be empty.")

    if not email:
        raise ValueError("Email cannot be empty.")

    if len(password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters."
        )

    if role not in VALID_ROLES:
        raise ValueError("Invalid user role.")

    existing_user = user_repository.get_user_by_email(
        db,
        email,
    )

    if existing_user is not None:
        raise ValueError("An account with this email already exists.")

    user = User(
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        is_active=True,
    )

    try:
        user_repository.create_user(db, user)

        db.commit()
        db.refresh(user)

        return user

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Unable to create user account because of a database constraint."
        ) from exc

    except Exception:
        db.rollback()
        raise


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    """
    Authenticate a user using email and password.

    Returns the User when credentials are valid and the
    account is active. Otherwise returns None.
    """

    user = user_repository.get_user_by_email(
        db,
        email,
    )

    if user is None:
        return None

    if not verify_password(
        password,
        user.password_hash,
    ):
        return None

    if not user.is_active:
        return None

    return user