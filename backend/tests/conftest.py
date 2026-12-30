import os

# Must be set before importing the app, so the tests never use the real database
os.environ["POSTGRES_DB"] = "finsight_test"

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.models import Base
from app.db.session import engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def create_test_database():
    connection = psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password,
        dbname="postgres",
        autocommit=True,
    )
    connection.execute("DROP DATABASE IF EXISTS finsight_test")
    connection.execute("CREATE DATABASE finsight_test")
    connection.close()


class FakeRedis:
    # A small copy of Redis, so the tests don't need the real one
    def __init__(self):
        self.notes = {}

    def set(self, name, value, nx, ex):
        if name in self.notes:
            return None
        self.notes[name] = value
        return True

    def delete(self, name):
        self.notes.pop(name, None)


@pytest.fixture(autouse=True)
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr("app.gmail.lock.redis_client", fake)
    return fake


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    return TestClient(app)