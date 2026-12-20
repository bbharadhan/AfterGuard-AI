from collections.abc import Generator
from functools import lru_cache
import logging

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ApiError
from app.core.settings import get_settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_engine() -> Engine | None:
    database_url = get_settings().database_url
    if not database_url:
        return None
    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


@lru_cache(maxsize=1)
def _get_session_factory() -> sessionmaker[Session] | None:
    engine = get_engine()
    if engine is None:
        return None
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db_session() -> Generator[Session, None, None]:
    session_factory = _get_session_factory()
    if session_factory is None:
        raise ApiError(
            status_code=503,
            code="service_not_ready",
            message="The service is not ready to process requests.",
        )
    with session_factory() as session:
        yield session


def check_database() -> bool:
    try:
        engine = get_engine()
        if engine is None:
            return False
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as error:
        logger.warning(
            "database readiness check failed",
            extra={"error_type": type(error).__name__},
        )
        return False


def dispose_engine() -> None:
    engine = get_engine()
    if engine is not None:
        engine.dispose()
    _get_session_factory.cache_clear()
    get_engine.cache_clear()
