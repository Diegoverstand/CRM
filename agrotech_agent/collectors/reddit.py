"""Colector de Reddit.

Usa el endpoint JSON público (sin credenciales) por defecto. Si se proveen
REDDIT_CLIENT_ID/SECRET y `praw` está instalado, podría extenderse a la API
oficial; aquí mantenemos la vía pública por simplicidad y cero fricción.
"""
from __future__ import annotations

import logging

from ..config import SETTINGS, SUBREDDITS
from .base import Item, clean_html, parse_date

log = logging.getLogger(__name__)


def collect() -> list[Item]:
    try:
        import requests
    except ImportError:
        log.warning("requests no instalado; se omite Reddit.")
        return []

    out: list[Item] = []
    headers = {"User-Agent": SETTINGS.user_agent}
    for sub in SUBREDDITS:
        url = f"https://www.reddit.com/r/{sub}/hot.json"
        try:
            resp = requests.get(
                url,
                params={"limit": SETTINGS.max_items_per_source},
                headers=headers,
                timeout=30,
            )
            resp.raise_for_status()
            children = resp.json().get("data", {}).get("children", [])
        except Exception as exc:  # noqa: BLE001
            log.warning("Reddit r/%s falló: %s", sub, exc)
            continue

        for child in children:
            d = child.get("data", {})
            if d.get("stickied"):
                continue
            permalink = d.get("permalink", "")
            out.append(
                Item(
                    source="reddit",
                    source_name=f"r/{sub}",
                    title=d.get("title", "(sin título)"),
                    url=f"https://www.reddit.com{permalink}" if permalink else d.get("url", ""),
                    summary=clean_html(d.get("selftext", ""))[:800],
                    published=parse_date(_epoch_to_iso(d.get("created_utc"))),
                    author=d.get("author"),
                    extra={
                        "score": d.get("score", 0),
                        "num_comments": d.get("num_comments", 0),
                        "external_url": d.get("url"),
                    },
                )
            )
    log.info("Reddit: %d items", len(out))
    return out


def _epoch_to_iso(epoch):
    if not epoch:
        return None
    from datetime import datetime, timezone

    try:
        return datetime.fromtimestamp(float(epoch), tz=timezone.utc)
    except (ValueError, TypeError, OSError):
        return None
