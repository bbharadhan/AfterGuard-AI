from contextlib import contextmanager

from sqlalchemy.exc import SQLAlchemyError

from app.persistence import database


class FakeConnection:
    def execute(self, statement):
        assert str(statement) == "SELECT 1"


class FakeEngine:
    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail

    @contextmanager
    def connect(self):
        if self.should_fail:
            raise SQLAlchemyError("simulated connection failure")
        yield FakeConnection()


def test_database_check_reports_unconfigured_database(monkeypatch) -> None:
    monkeypatch.setattr(database, "get_engine", lambda: None)

    assert database.check_database() is False


def test_database_check_executes_lightweight_probe(monkeypatch) -> None:
    monkeypatch.setattr(database, "get_engine", lambda: FakeEngine())

    assert database.check_database() is True


def test_database_check_handles_unavailable_database(monkeypatch) -> None:
    monkeypatch.setattr(database, "get_engine", lambda: FakeEngine(should_fail=True))

    assert database.check_database() is False
