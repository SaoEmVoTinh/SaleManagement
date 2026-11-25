import os
# Ensure tests run against in-memory SQLite without contacting external PostgreSQL
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["ENVIRONMENT"] = "testing"

import pytest
from sqlalchemy import create_engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.sql.elements import TextClause
from app.core.database import Base


@compiles(TextClause, "sqlite")
def _compile_pg_defaults_for_sqlite(element, compiler, **kw):
    """Translate PostgreSQL-only server_default expressions when running SQLite unit tests."""
    sql = element.text
    if sql == "gen_random_uuid()":
        return (
            "(lower(hex(randomblob(4)) || '-' || hex(randomblob(2)) || '-4' || "
            "substr(hex(randomblob(2)),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || "
            "substr(hex(randomblob(2)),2) || '-' || hex(randomblob(6))))"
        )
    if sql == "now()":
        return "CURRENT_TIMESTAMP"
    if sql == "(now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date":
        return "CURRENT_DATE"
    if "::" in sql:
        return sql.split("::")[0]
    return compiler.visit_textclause(element, **kw)


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        echo=False,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    yield engine


@pytest.fixture(scope="function")
def db_session(test_engine):
    # Re-create all tables for each test function to guarantee isolation
    Base.metadata.create_all(bind=test_engine)
    Session = sessionmaker(bind=test_engine)
    session = Session()

    yield session

    session.close()
    Base.metadata.drop_all(bind=test_engine)
