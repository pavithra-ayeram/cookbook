from datetime import datetime, timezone
from typing import Iterable, Optional


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(value: Optional[datetime]) -> Optional[datetime]:
    """Databases such as SQLite/MySQL hand back naive datetimes; they are always UTC."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def normalise_name(value: str) -> str:
    """Lower-case, trim and collapse inner whitespace (used for ingredient names)."""
    return " ".join(value.strip().lower().split())


def pack_tags(tags: Iterable[str]) -> str:
    """Store a list of tags as ',a,b,' so a LIKE '%,a,%' matches whole tags only."""
    cleaned = [t for t in tags if t]
    return "," + ",".join(cleaned) + "," if cleaned else ","


def unpack_tags(value: Optional[str]) -> list[str]:
    return [t for t in (value or "").split(",") if t]


def escape_like(value: str, escape: str = "/") -> str:
    """Escape LIKE wildcards in user input (the query must pass escape='/')."""
    return (
        value.replace(escape, escape + escape)
        .replace("%", escape + "%")
        .replace("_", escape + "_")
    )
