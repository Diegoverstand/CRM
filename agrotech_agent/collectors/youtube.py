"""Colector de YouTube vía Data API v3 (requiere YOUTUBE_API_KEY).

Para cada query relevante busca videos recientes y opcionalmente intenta bajar
la transcripción (si `youtube-transcript-api` está instalada) para enriquecer
el resumen posterior.
"""
from __future__ import annotations

import logging

from ..config import SETTINGS, YOUTUBE_QUERIES
from .base import Item, clean_html

log = logging.getLogger(__name__)


def collect() -> list[Item]:
    if not SETTINGS.youtube_api_key:
        log.info("YOUTUBE_API_KEY no configurada; se omite YouTube.")
        return []
    try:
        import requests
    except ImportError:
        log.warning("requests no instalado; se omite YouTube.")
        return []

    out: list[Item] = []
    for query in YOUTUBE_QUERIES:
        try:
            resp = requests.get(
                "https://www.googleapis.com/youtube/v3/search",
                params={
                    "part": "snippet",
                    "q": query,
                    "type": "video",
                    "order": "date",
                    "maxResults": min(SETTINGS.max_items_per_source, 10),
                    "relevanceLanguage": "es",
                    "key": SETTINGS.youtube_api_key,
                },
                timeout=30,
            )
            resp.raise_for_status()
            results = resp.json().get("items", [])
        except Exception as exc:  # noqa: BLE001
            log.warning("YouTube query '%s' falló: %s", query, exc)
            continue

        for r in results:
            vid = (r.get("id") or {}).get("videoId")
            sn = r.get("snippet", {})
            if not vid:
                continue
            transcript = _try_transcript(vid)
            out.append(
                Item(
                    source="youtube",
                    source_name=sn.get("channelTitle", "YouTube"),
                    title=sn.get("title", "(sin título)"),
                    url=f"https://www.youtube.com/watch?v={vid}",
                    summary=(transcript or clean_html(sn.get("description")))[:1500],
                    published=sn.get("publishedAt"),
                    author=sn.get("channelTitle"),
                    extra={"query": query, "video_id": vid, "has_transcript": bool(transcript)},
                )
            )
    log.info("YouTube: %d items", len(out))
    return out


def _try_transcript(video_id: str) -> str | None:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        return None
    try:
        chunks = YouTubeTranscriptApi.get_transcript(video_id, languages=["es", "en"])
        return " ".join(c["text"] for c in chunks)
    except Exception:  # noqa: BLE001
        return None
