"""Helpers for recognising which database constraint rejected a write."""

from sqlalchemy.exc import IntegrityError

UNIQUE_VIOLATION = "23505"
FOREIGN_KEY_VIOLATION = "23503"
RESTRICT_VIOLATION = "23001"
EXCLUSION_VIOLATION = "23P01"
CHECK_VIOLATION = "23514"


def sqlstate(exc: IntegrityError) -> str | None:
    return getattr(exc.orig, "sqlstate", None)


def constraint_name(exc: IntegrityError) -> str | None:
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def is_reference_violation(exc: IntegrityError) -> bool:
    """A delete blocked because other rows still point at this one."""
    return sqlstate(exc) in (FOREIGN_KEY_VIOLATION, RESTRICT_VIOLATION)
