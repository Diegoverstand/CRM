"""Colector de noticias vía RSS (y NewsAPI opcional)."""
from __future__ import annotations

import logging

from ..config import NEWS_RSS_FEEDS, SETTINGS, TOPICS
from .base import Item, clean_html, parse_date

log = logging.getLogger(__name__)


def collect() -> list[Item]:
    items: list[Item] = []
    items += _collect_rss()
    if SETTINGS.newsapi_key:
        items += _collect_newsapi()
    return items


def _collect_rss() -> list[Item]:
    try:
        import feedparser
    except ImportError:
        log.warning("feedparser no instalado; se omite RSS de noticias.")
        return []

    out: list[Item] = []
    for feed_url in NEWS_RSS_FEEDS:
        try:
            parsed = feedparser.parse(feed_url)
        except Exception as exc:  # noqa: BLE001
            log.warning("Error parseando feed %s: %s", feed_url, exc)
            continue
        feed_title = parsed.feed.get("title", feed_url) if hasattr(parsed, "feed") else feed_url
        for entry in parsed.entries[: SETTINGS.max_items_per_source]:
            out.append(
                Item(
                    source="news",
                    source_name=feed_title,
                    title=entry.get("title", "(sin título)"),
                    url=entry.get("link", ""),
                    summary=clean_html(entry.get("summary") or entry.get("description")),
                    published=parse_date(entry.get("published_parsed") or entry.get("updated_parsed")),
                    author=entry.get("author"),
                )
            )
    log.info("RSS noticias: %d items", len(out))
    return out


def _collect_newsapi() -> list[Item]:
    """NewsAPI.org como complemento (requiere NEWSAPI_KEY)."""
    try:
        import requests
    except ImportError:
        return []

    out: list[Item] = []
    query = " OR ".join(f'"{t}"' for t in TOPICS[:6])
    try:
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": query,
                "language": "es",
                "sortBy": "publishedAt",
                "pageSize": SETTINGS.max_items_per_source,
                "apiKey": SETTINGS.newsapi_key,
            },
            timeout=30,
            headers={"User-Agent": SETTINGS.user_agent},
        )
        resp.raise_for_status()
        for art in resp.json().get("articles", []):
            out.append(
                Item(
                    source="news",
                    source_name=(art.get("source") or {}).get("name", "NewsAPI"),
                    title=art.get("title", "(sin título)"),
                    url=art.get("url", ""),
                    summary=clean_html(art.get("description")),
                    published=art.get("publishedAt"),
                    author=art.get("author"),
                )
            )
    except Exception as exc:  # noqa: BLE001
        log.warning("NewsAPI falló: %s", exc)
    log.info("NewsAPI: %d items", len(out))
    return out
