"""Colector de Reddit.

Reddit bloquea el endpoint JSON anónimo desde IPs de datacenter/cloud (HTTP 403).
Por eso, si se proveen REDDIT_CLIENT_ID/REDDIT_CLIENT_SECRET, usamos OAuth oficial
(application-only / client credentials) contra oauth.reddit.com, que es lo que
funciona de forma fiable en CI/cloud. Si no hay credenciales, se intenta el JSON
público (sirve en muchas IPs residenciales/locales) y, si falla, se omite.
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

    token = _get_oauth_token(requests)
    if token:
        return _collect_oauth(requests, token)
    return _collect_public(requests)


def _get_oauth_token(requests) -> str | None:
    """Obtiene un bearer token application-only si hay credenciales."""
    if not (SETTINGS.reddit_client_id and SETTINGS.reddit_client_secret):
        return None
    try:
        resp = requests.post(
            "https://www.reddit.com/api/v1/access_token",
            auth=(SETTINGS.reddit_client_id, SETTINGS.reddit_client_secret),
            data={"grant_type": "client_credentials"},
            headers={"User-Agent": SETTINGS.user_agent},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json().get("access_token")
    except Exception as exc:  # noqa: BLE001
        log.warning("OAuth de Reddit falló (%s); se intenta JSON público.", exc)
        return None


def _collect_oauth(requests, token: str) -> list[Item]:
    headers = {"User-Agent": SETTINGS.user_agent, "Authorization": f"bearer {token}"}
    out: list[Item] = []
    for sub in SUBREDDITS:
        url = f"https://oauth.reddit.com/r/{sub}/hot"
        out += _fetch_listing(requests, url, headers, sub)
    log.info("Reddit (OAuth): %d items", len(out))
    return out


def _collect_public(requests) -> list[Item]:
    headers = {"User-Agent": SETTINGS.user_agent}
    out: list[Item] = []
    for sub in SUBREDDITS:
        url = f"https://www.reddit.com/r/{sub}/hot.json"
        out += _fetch_listing(requests, url, headers, sub)
    if not out:
        log.warning(
            "Reddit devolvió 0 items (probable 403 desde IP de cloud). "
            "Configura REDDIT_CLIENT_ID/REDDIT_CLIENT_SECRET para OAuth."
        )
    log.info("Reddit (público): %d items", len(out))
    return out


def _fetch_listing(requests, url: str, headers: dict, sub: str) -> list[Item]:
    try:
        resp = requests.get(
            url, params={"limit": SETTINGS.max_items_per_source}, headers=headers, timeout=30
        )
        resp.raise_for_status()
        children = resp.json().get("data", {}).get("children", [])
    except Exception as exc:  # noqa: BLE001
        log.warning("Reddit r/%s falló: %s", sub, exc)
        return []

    items: list[Item] = []
    for child in children:
        d = child.get("data", {})
        if d.get("stickied"):
            continue
        permalink = d.get("permalink", "")
        items.append(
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
    return items


def _epoch_to_iso(epoch):
    if not epoch:
        return None
    from datetime import datetime, timezone

    try:
        return datetime.fromtimestamp(float(epoch), tz=timezone.utc)
    except (ValueError, TypeError, OSError):
        return None
