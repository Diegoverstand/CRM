"""Persistencia del 'repositorio inteligente' Agrotech.

- Guarda los items crudos por día (json).
- Mantiene un índice de IDs ya vistos para deduplicar entre corridas.
- Guarda los reportes markdown diarios (la fuente para NotebookLM).
"""
from __future__ import annotations

import json
import logging
from datetime import date
from pathlib import Path

from .collectors.base import Item
from .config import RAW_DIR, REPORTS_DIR, DATA_DIR

log = logging.getLogger(__name__)

SEEN_INDEX = DATA_DIR / "seen_index.json"


def _load_seen() -> set[str]:
    if SEEN_INDEX.exists():
        try:
            return set(json.loads(SEEN_INDEX.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            return set()
    return set()


def _save_seen(seen: set[str]) -> None:
    SEEN_INDEX.write_text(json.dumps(sorted(seen)), encoding="utf-8")


def dedupe_new(items: list[Item]) -> list[Item]:
    """Devuelve solo los items cuyo id no se había visto antes; actualiza el índice."""
    seen = _load_seen()
    fresh = []
    for it in items:
        if it.id not in seen:
            fresh.append(it)
            seen.add(it.id)
    _save_seen(seen)
    log.info("Dedupe: %d nuevos de %d totales", len(fresh), len(items))
    return fresh


def save_raw(items: list[Item], day: date | None = None) -> Path:
    day = day or date.today()
    path = RAW_DIR / f"{day.isoformat()}.json"
    payload = [it.to_dict() for it in items]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def save_report(markdown: str, day: date | None = None) -> Path:
    day = day or date.today()
    path = REPORTS_DIR / f"agrotech-report-{day.isoformat()}.md"
    path.write_text(markdown, encoding="utf-8")
    log.info("Reporte guardado en %s", path)
    return path


def latest_report() -> tuple[str, Path] | None:
    reports = sorted(REPORTS_DIR.glob("agrotech-report-*.md"))
    if not reports:
        return None
    p = reports[-1]
    return p.read_text(encoding="utf-8"), p


def list_reports() -> list[Path]:
    return sorted(REPORTS_DIR.glob("agrotech-report-*.md"), reverse=True)
