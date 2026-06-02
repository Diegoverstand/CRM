"""Tipos y utilidades compartidas por los colectores."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone

from ..config import RELEVANCE_KEYWORDS


@dataclass
class Item:
    """Una pieza de contenido recolectada de cualquier fuente."""

    source: str                 # "news" | "youtube" | "podcast" | "reddit"
    source_name: str            # nombre del feed/canal/subreddit
    title: str
    url: str
    summary: str = ""           # texto/descripción original (puede ser largo)
    published: str | None = None  # ISO 8601
    author: str | None = None
    extra: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        return hashlib.sha1(self.url.encode("utf-8")).hexdigest()[:12]

    def relevance_score(self) -> int:
        """Score simple por aparición de palabras clave en título + resumen."""
        text = f"{self.title} {self.summary}".lower()
        return sum(1 for kw in RELEVANCE_KEYWORDS if kw in text)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["id"] = self.id
        d["relevance"] = self.relevance_score()
        return d


def clean_html(text: str | None) -> str:
    """Quita tags HTML y normaliza espacios de una descripción."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&[a-z]+;", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_date(value) -> str | None:
    """Normaliza distintas representaciones de fecha a ISO 8601, si se puede."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat()
    # struct_time de feedparser
    if hasattr(value, "tm_year"):
        try:
            return datetime(*value[:6], tzinfo=timezone.utc).isoformat()
        except (ValueError, TypeError):
            return None
    if isinstance(value, str):
        return value
    return None


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
