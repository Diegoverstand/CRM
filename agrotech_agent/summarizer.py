"""Resumen e identificación de tendencias usando Claude API.

Si ANTHROPIC_API_KEY no está disponible, hace un fallback puramente extractivo
(agrupa por fuente y lista los items más relevantes) para que el pipeline nunca
se rompa.
"""
from __future__ import annotations

import json
import logging
from collections import defaultdict

from .collectors.base import Item
from .config import SETTINGS

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """Eres un analista senior de inteligencia de mercado especializado en \
Agrotecnología, agricultura inteligente, agtech y soberanía alimentaria. Recibes un \
conjunto de items recolectados hoy de noticias, YouTube, podcasts y Reddit. Tu trabajo \
es producir un brief ejecutivo diario en español, accionable y conciso.

Devuelve EXCLUSIVAMENTE un objeto JSON válido con esta forma:
{
  "resumen_ejecutivo": "2-4 frases con lo más importante del día",
  "tendencias": ["tendencia 1", "tendencia 2", ...],
  "novedades": [{"titulo": "...", "por_que_importa": "...", "fuente": "...", "url": "..."}],
  "tecnologias_emergentes": ["..."],
  "recomendaciones": ["acción o recomendación concreta", ...],
  "para_profundizar": ["pregunta o tema sugerido para investigar en NotebookLM", ...]
}
No incluyas texto fuera del JSON."""


def summarize(items: list[Item]) -> dict:
    if not items:
        return _empty_brief()
    if SETTINGS.anthropic_api_key:
        try:
            return _summarize_with_claude(items)
        except Exception as exc:  # noqa: BLE001
            log.warning("Claude falló (%s); usando fallback extractivo.", exc)
    return _extractive_fallback(items)


def _summarize_with_claude(items: list[Item]) -> dict:
    from anthropic import Anthropic

    client = Anthropic(api_key=SETTINGS.anthropic_api_key)

    # Top items por relevancia para acotar tokens.
    ranked = sorted(items, key=lambda i: i.relevance_score(), reverse=True)[:60]
    compact = [
        {
            "fuente": it.source,
            "origen": it.source_name,
            "titulo": it.title,
            "url": it.url,
            "resumen": it.summary[:500],
            "fecha": it.published,
        }
        for it in ranked
    ]
    user_msg = (
        "Items recolectados hoy (JSON):\n"
        + json.dumps(compact, ensure_ascii=False)
        + "\n\nGenera el brief diario en el formato JSON indicado."
    )

    resp = client.messages.create(
        model=SETTINGS.claude_model,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )
    text = "".join(block.text for block in resp.content if block.type == "text").strip()
    # Recortar a JSON por si el modelo agrega texto.
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1:
        text = text[start : end + 1]
    return json.loads(text)


def _extractive_fallback(items: list[Item]) -> dict:
    by_source: dict[str, list[Item]] = defaultdict(list)
    for it in sorted(items, key=lambda i: i.relevance_score(), reverse=True):
        by_source[it.source].append(it)

    novedades = []
    for source, group in by_source.items():
        for it in group[:5]:
            novedades.append(
                {
                    "titulo": it.title,
                    "por_que_importa": f"Item relevante de {it.source_name} (score {it.relevance_score()}).",
                    "fuente": f"{source} · {it.source_name}",
                    "url": it.url,
                }
            )

    return {
        "resumen_ejecutivo": (
            f"Se recolectaron {len(items)} items nuevos sobre agrotech "
            f"desde {len(by_source)} tipos de fuente. "
            "(Resumen automático extractivo; configura ANTHROPIC_API_KEY para análisis con IA.)"
        ),
        "tendencias": [f"Actividad en {s}: {len(g)} items" for s, g in by_source.items()],
        "novedades": novedades,
        "tecnologias_emergentes": [],
        "recomendaciones": [
            "Configura ANTHROPIC_API_KEY para obtener análisis de tendencias y recomendaciones con IA."
        ],
        "para_profundizar": [it["titulo"] for it in novedades[:5]],
    }


def _empty_brief() -> dict:
    return {
        "resumen_ejecutivo": "No se recolectaron items nuevos hoy.",
        "tendencias": [],
        "novedades": [],
        "tecnologias_emergentes": [],
        "recomendaciones": [],
        "para_profundizar": [],
    }
