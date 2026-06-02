"""Colectores de fuentes para el agente Agrotech."""
from __future__ import annotations

import logging

from .base import Item
from . import rss_news, reddit, youtube, podcasts

log = logging.getLogger(__name__)

# Cada colector expone collect() -> list[Item]
COLLECTORS = {
    "news": rss_news.collect,
    "reddit": reddit.collect,
    "youtube": youtube.collect,
    "podcast": podcasts.collect,
}


def collect_all(sources: list[str] | None = None) -> list[Item]:
    """Ejecuta los colectores indicados (o todos) y devuelve los items unidos."""
    sources = sources or list(COLLECTORS)
    items: list[Item] = []
    for name in sources:
        fn = COLLECTORS.get(name)
        if not fn:
            continue
        try:
            items += fn()
        except Exception as exc:  # noqa: BLE001
            log.exception("Colector '%s' falló por completo: %s", name, exc)
    return items


__all__ = ["Item", "collect_all", "COLLECTORS"]
