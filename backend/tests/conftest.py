"""Shared test fixtures."""

import os

# Set env BEFORE any app imports
os.environ["USE_MOCK_DATA"] = "true"
os.environ["DATABASE_URL"] = "sqlite:///./test_delivery.db"

import pytest
from sqlalchemy.orm import sessionmaker

from app.database import Base, engine as app_engine
from app.main import app
from app.services.ingestion import IngestionService


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    """Create tables and load mock data for all tests."""
    Base.metadata.create_all(bind=app_engine)
    # Load mock data so API tests have data to query
    Session = sessionmaker(bind=app_engine)
    session = Session()
    svc = IngestionService(session)
    svc.sync_all()
    session.close()
    yield
    Base.metadata.drop_all(bind=app_engine)
    if os.path.exists("./test_delivery.db"):
        os.remove("./test_delivery.db")


@pytest.fixture
def db_session():
    Session = sessionmaker(bind=app_engine)
    session = Session()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    return TestClient(app)
