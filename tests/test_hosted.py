"""Hosted entry point tests run without any network credentials."""

import os
from contextlib import contextmanager

import pytest

from database import hosted


def config():
    return {
        "host": "mysql.railway.internal",
        "database": hosted.DEMO_DB,
        "user": "sih_demo_app",
        "password": "x" * 24,
    }


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("host", "127.0.0.1"),
        ("host", "mysql.railway.internal.example.org"),
        ("database", "sales_intelligence_hub_guvi"),
        ("user", "root"),
        ("password", ""),
    ],
)
def test_reject_non_demo(field, value):
    with pytest.raises(hosted.ConfigurationError):
        hosted.validate_target({**config(), field: value})


def test_launch_and_secret_removal(monkeypatch):
    @contextmanager
    def fake_connection(**kwargs):
        class Cursor:
            def execute(self, sql):
                assert sql == "SELECT 1"

        yield Cursor()

    events = []
    monkeypatch.setattr(hosted, "settings", config)
    monkeypatch.setattr(hosted, "transaction", fake_connection)
    monkeypatch.setattr(hosted, "provision", lambda: events.append("seed"))
    monkeypatch.setattr(hosted, "check_demo", lambda: events.append("check"))
    monkeypatch.setattr(
        os, "execve", lambda executable, args, env: events.append((args, env))
    )
    monkeypatch.setenv("PORT", "8080")
    for name in (
        "DB_OWNER_PASSWORD",
        "DEMO_ADMIN_PASSWORD",
        "DEMO_SUPER_PASSWORD",
        "MYSQL_URL",
        "SIH_BOOTSTRAP",
    ):
        monkeypatch.setenv(name, "1")
    hosted.start()
    assert events[:2] == ["seed", "check"]
    args, env = events[2]
    assert "--server.port=8080" in args and "--server.address=0.0.0.0" in args
    assert not any(
        k.startswith(("DB_OWNER", "DEMO_", "MYSQL", "SIH_BOOTSTRAP")) for k in env
    )
    events.clear()
    monkeypatch.delenv("SIH_BOOTSTRAP")
    hosted.start()
    assert events[0] == "check"
