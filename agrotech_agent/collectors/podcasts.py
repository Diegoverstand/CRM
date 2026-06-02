"""Colector de podcasts.

Descubre podcasts relevantes vía iTunes Search API (sin key) y luego parsea su
feed RSS para extraer los episodios más recientes.
"""
from __future__ import annotations

import logging

from ..config import PODCAST_QUERIES, SETTINGS
from .base import Item, clean_html, parse_date

log = logging.getLogger(__name__)


def collect() -> list[Item]:
    try:
        import requests
    except ImportError:
        log.warning("requests no instalado; se omite podcasts.")
        return []
    try:
        import feedparser
    except ImportError:
        log.warning("feedparser no instalado; se omite podcasts.")
        return []

    feed_urls: dict[str, str] = {}  # nombre -> feedUrl (dedup)
    for query in PODCAST_QUERIES:
        try:
            resp = requests.get(
                "https://itunes.apple.com/search",
                params={"term": query, "media": "podcast", "limit": 4},
                timeout=30,
                headers={"User-Agent": SETTINGS.user_agent},
            )
            resp.raise_for_status()
            for r in resp.json().get("results", []):
                feed = r.get("feedUrl")
                name = r.get("collectionName")
                if feed and name:
                    feed_urls.setdefault(name, feed)
        except Exception as exc:  # noqa: BLE001
            log.warning("iTunes search '%s' falló: %s", query, exc)

    out: list[Item] = []
    for name, feed in feed_urls.items():
        try:
            parsed = feedparser.parse(feed)
        except Exception as exc:  # noqa: BLE001
            log.warning("Feed podcast %s falló: %s", feed, exc)
            continue
        for entry in parsed.entries[:3]:  # episodios recientes por podcast
            out.append(
                Item(
                    source="podcast",
                    source_name=name,
                    title=entry.get("title", "(sin título)"),
                    url=entry.get("link", feed),
                    summary=clean_html(entry.get("summary") or entry.get("subtitle"))[:1500],
                    published=parse_date(entry.get("published_parsed")),
                    author=name,
                )
            )
    log.info("Podcasts: %d items (de %d feeds)", len(out), len(feed_urls))
    return out
