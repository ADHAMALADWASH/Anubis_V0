"""
database/db.py
───────────────
SQLAlchemy engine, session factory, and tenant scoping middleware for ANUBIS.
"""

from __future__ import annotations

import contextvars
from contextlib import contextmanager
from typing import Generator, Optional

from loguru import logger
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker, with_loader_criteria

from app.core.config import settings

# ── Context variable that holds the active club_id ────────────────────────────
_active_club_id: contextvars.ContextVar[Optional[int]] = contextvars.ContextVar(
    "_active_club_id", default=None
)


def get_active_club_id() -> Optional[int]:
    """Return the club_id currently bound to this execution context."""
    return _active_club_id.get()


def set_active_club_id(club_id: Optional[int]) -> contextvars.Token:
    """
    Bind a club_id to the current context.
    Returns a Token so the caller can restore the previous value.
    """
    return _active_club_id.set(club_id)


def reset_active_club_id(token: contextvars.Token) -> None:
    _active_club_id.reset(token)


# ── Engine ────────────────────────────────────────────────────────────────────
_is_sqlite = settings.DATABASE_URL.startswith("sqlite")

_engine_kwargs: dict = {
    "echo": settings.DEBUG,
    "future": True,
}
if not _is_sqlite:
    _engine_kwargs.update({
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_timeout": settings.DB_POOL_TIMEOUT,
        "pool_pre_ping": True,
    })

engine = create_engine(settings.DATABASE_URL, **_engine_kwargs)

# ── Session Factory ───────────────────────────────────────────────────────────
SessionFactory: sessionmaker[Session] = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)

SessionLocal = SessionFactory


# ── ORM-Level club_id Scoping Middleware ──────────────────────────────────────
def _apply_club_scope(execute_state):
    """
    SQLAlchemy do_orm_execute event handler.
    Automatically appends a WHERE club_id = <active_club_id> filter to
    every ORM query against a model that inherits ClubScopedMixin.
    """
    from database.models import ClubScopedMixin  # local import to avoid circularity

    club_id = get_active_club_id()
    if club_id is None:
        return  # No scope active (admin / migration context)

    if execute_state.is_select and not execute_state.is_column_load:
        execute_state.statement = execute_state.statement.options(
            with_loader_criteria(
                ClubScopedMixin,
                lambda cls: cls.club_id == club_id,
                include_aliases=True
            )
        )


# Attach the listener
try:
    event.listen(Session, "do_orm_execute", _apply_club_scope)
    logger.debug("Club-scope ORM middleware registered on Session.do_orm_execute")
except Exception as exc:
    logger.warning(f"Could not attach club scope middleware: {exc}")


# ── Public Session Context Managers ──────────────────────────────────────────
@contextmanager
def get_db() -> Generator[Session, None, None]:
    """
    Yield a plain DB session (no club scoping).
    Use for admin, migrations, and background tasks.
    """
    session: Session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def get_scoped_db(club_id: int) -> Generator[Session, None, None]:
    """
    Yield a DB session with club_id bound to the context variable.
    All ORM queries against ClubScopedMixin models within this block
    are automatically filtered to club_id.
    """
    token = set_active_club_id(club_id)
    session: Session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        reset_active_club_id(token)


def verify_club_access(db: Session, club_id: int, entity) -> bool:
    """
    Explicit ownership gate.
    Raises PermissionError if entity.club_id != club_id.
    """
    entity_club = getattr(entity, "club_id", None)
    if entity_club != club_id:
        raise PermissionError(
            f"Club {club_id} has no access to {entity.__class__.__name__} "
            f"owned by club {entity_club}."
        )
    return True


def is_my_team(player_or_event, club_id: int) -> bool:
    """
    is_my_team() gate used by all downstream analytics layers.
    """
    if getattr(player_or_event, "club_id", None) != club_id:
        return False
    if getattr(player_or_event, "team_flag", None) == "OPPONENT":
        return False
    return True


set_club_context = set_active_club_id
