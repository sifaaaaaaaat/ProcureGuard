from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User


def get_user_by_email(
    db: Session,
    email: str,
) -> User | None:
    """Find a user by email, ignoring case."""

    normalized_email = email.strip().lower()

    statement = select(User).where(
        func.lower(User.email) == normalized_email
    )

    return db.scalar(statement)


def get_user_by_id(
    db: Session,
    user_id: int,
) -> User | None:
    """Find a user by primary key."""

    return db.get(User, user_id)


def create_user(
    db: Session,
    user: User,
) -> User:
    """Add a user to the current database transaction."""

    db.add(user)
    db.flush()

    return user