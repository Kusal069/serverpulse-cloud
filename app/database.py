"""SQLAlchemy database engine and session management (Aurora Serverless v2 ready)."""

import time
from collections.abc import Generator
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Declarative base class for relational database models."""


def _build_engine():
    url = settings.resolved_database_url
    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
            future=True,
        )
    # pool_pre_ping + pool_recycle gracefully handles Aurora Serverless v2 auto-pause wakeups
    pg_engine = create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=5,
        max_overflow=10,
        connect_args={"connect_timeout": 20},
        future=True,
    )

    if settings.aurora_auth_mode.lower() == "iam" and settings.aurora_host:
        import boto3

        rds_client = boto3.client("rds", region_name=settings.aws_region)

        @event.listens_for(pg_engine, "do_connect")
        def _inject_iam_auth_token(_dialect, _conn_rec, _cargs, cparams):
            token = rds_client.generate_db_auth_token(
                DBHostname=settings.aurora_host,
                Port=settings.aurora_port,
                DBUsername=settings.aurora_user,
                Region=settings.aws_region,
            )
            cparams["password"] = token
            cparams["sslmode"] = settings.aurora_sslmode

    return pg_engine


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    """Create relational tables if they do not already exist."""
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a transactional database session per API request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_health(db: Session) -> tuple[bool, float, str]:
    """Execute a lightweight SELECT 1 probe and measure database round-trip latency."""
    start = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return True, latency_ms, settings.database_engine_label
    except Exception as exc:  # pragma: no cover
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return False, latency_ms, f"Error: {type(exc).__name__}"
