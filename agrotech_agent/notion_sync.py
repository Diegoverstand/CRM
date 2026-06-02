"""Salida a Notion: guarda cada reporte diario como una página en una base de datos.

Usa la API oficial de Notion (vía requests, sin dependencias extra). Requiere:
  - NOTION_TOKEN: token de una integración interna de Notion.
  - NOTION_DATABASE_ID: base de datos destino (compartida con la integración).

La base de datos debe tener al menos una propiedad de tipo título. El módulo
detecta su nombre automáticamente. Degrada de forma elegante si no está
configurado o si falta `requests`.
"""
from __future__ import annotations

import logging
import os

from .collectors.base import Item

log = logging.getLogger(__name__)

NOTION_VERSION = "2022-06-28"
_API = "https://api.notion.com/v1"
_MAX_TEXT = 1900  # margen bajo el límite de 2000 chars por rich_text


def _token() -> str | None:
    return os.getenv("NOTION_TOKEN")


def _database_id() -> str | None:
    return os.getenv("NOTION_DATABASE_ID")


def is_configured() -> bool:
    return bool(_token() and _database_id())


def push_report(brief: dict, items: list[Item], title: str) -> str | None:
    """Crea una página en la base de datos Notion. Devuelve el page id o None."""
    if not is_configured():
        log.info("Notion no configurado (faltan NOTION_TOKEN/NOTION_DATABASE_ID); se omite.")
        return None
    try:
        import requests
    except ImportError:
        log.warning("requests no instalado; se omite Notion.")
        return None

    headers = {
        "Authorization": f"Bearer {_token()}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }

    title_prop = _find_title_property(requests, headers)
    if not title_prop:
        log.warning("No se encontró propiedad de título en la base Notion; se omite.")
        return None

    payload = {
        "parent": {"database_id": _database_id()},
        "properties": {
            title_prop: {"title": [{"text": {"content": title[:_MAX_TEXT]}}]}
        },
        "children": _blocks_from_brief(brief, items),
    }
    try:
        resp = requests.post(f"{_API}/pages", headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        page_id = resp.json().get("id")
        log.info("Reporte publicado en Notion: %s", page_id)
        return page_id
    except Exception as exc:  # noqa: BLE001
        detail = getattr(getattr(exc, "response", None), "text", "")
        log.warning("Publicación en Notion falló: %s %s", exc, detail)
        return None


def _find_title_property(requests, headers) -> str | None:
    try:
        resp = requests.get(f"{_API}/databases/{_database_id()}", headers=headers, timeout=30)
        resp.raise_for_status()
        props = resp.json().get("properties", {})
        for name, meta in props.items():
            if meta.get("type") == "title":
                return name
    except Exception as exc:  # noqa: BLE001
        log.warning("No se pudo leer el esquema de la base Notion: %s", exc)
    return None


# --- Construcción de bloques Notion a partir del brief ---

def _heading(text: str) -> dict:
    return {
        "object": "block",
        "type": "heading_2",
        "heading_2": {"rich_text": [{"type": "text", "text": {"content": text[:_MAX_TEXT]}}]},
    }


def _paragraph(text: str) -> dict:
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {"rich_text": [{"type": "text", "text": {"content": text[:_MAX_TEXT]}}]},
    }


def _bullet(text: str, url: str | None = None) -> dict:
    rich = {"type": "text", "text": {"content": text[:_MAX_TEXT]}}
    if url:
        rich["text"]["link"] = {"url": url}
    return {
        "object": "block",
        "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": [rich]},
    }


def _blocks_from_brief(brief: dict, items: list[Item]) -> list[dict]:
    blocks: list[dict] = []

    blocks.append(_heading("📌 Resumen ejecutivo"))
    blocks.append(_paragraph(brief.get("resumen_ejecutivo", "—")))

    for header, key in [
        ("📈 Tendencias", "tendencias"),
        ("🔬 Tecnologías emergentes", "tecnologias_emergentes"),
        ("✅ Recomendaciones", "recomendaciones"),
        ("🔎 Para profundizar en NotebookLM", "para_profundizar"),
    ]:
        values = brief.get(key) or []
        if values:
            blocks.append(_heading(header))
            for v in values:
                blocks.append(_bullet(str(v)))

    novedades = brief.get("novedades") or []
    if novedades:
        blocks.append(_heading("🆕 Novedades destacadas"))
        for n in novedades:
            blocks.append(_bullet(n.get("titulo", "—"), n.get("url")))
            if n.get("por_que_importa"):
                blocks.append(_paragraph(f"Por qué importa: {n['por_que_importa']}"))

    if items:
        blocks.append(_heading(f"🗂️ Fuentes recolectadas ({len(items)})"))
        # Notion limita a 100 bloques por request; acotamos el índice.
        for it in items[: max(0, 95 - len(blocks))]:
            blocks.append(_bullet(f"[{it.source}] {it.title}", it.url))

    return blocks[:100]
