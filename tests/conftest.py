import pytest

from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, text
from sqlalchemy.orm import Session

import app.models.registry

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture(scope="session")
def test_engine():
    # Always use the dedicated test database.
    test_url = URL.create(
        drivername="postgresql+psycopg",
        username=settings.database_user,
        password=settings.database_password.get_secret_value(),
        host=settings.database_host,
        port=settings.database_port,
        database="procureguard_test",
    )

    engine = create_engine(test_url, pool_pre_ping=True)

    # Safety check: never allow tests to touch the development database.
    with engine.connect() as connection:
        database_name = connection.scalar(
            text("SELECT current_database()")
        )

    if database_name != "procureguard_test":
        engine.dispose()
        raise RuntimeError(
            "Tests must run against procureguard_test only."
        )

    # Reset only the dedicated test database.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_connection(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()

    yield connection

    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_connection):
    def override_get_db():
        db = Session(
            bind=db_connection,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)