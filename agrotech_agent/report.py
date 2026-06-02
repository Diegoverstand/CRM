"""Construcción del reporte markdown diario (la fuente para NotebookLM)."""
from __future__ import annotations

from datetime import date

from .collectors.base import Item


def build_markdown(brief: dict, items: list[Item], day: date | None = None) -> str:
    day = day or date.today()
    lines: list[str] = []
    add = lines.append

    add(f"# 🌾 Inteligencia Agrotech — Reporte diario {day.isoformat()}")
    add("")
    add("> Generado automáticamente por el Agente de Inteligencia Agrotech.")
    add("> Temas: agrotech · agricultura inteligente · soberanía alimentaria · agtech.")
    add("")

    add("## 📌 Resumen ejecutivo")
    add(brief.get("resumen_ejecutivo", "—"))
    add("")

    _section_list(add, "## 📈 Tendencias", brief.get("tendencias", []))
    _section_list(add, "## 🔬 Tecnologías emergentes", brief.get("tecnologias_emergentes", []))

    add("## 🆕 Novedades destacadas")
    novedades = brief.get("novedades", [])
    if novedades:
        for n in novedades:
            titulo = n.get("titulo", "—")
            url = n.get("url", "")
            header = f"### [{titulo}]({url})" if url else f"### {titulo}"
            add(header)
            if n.get("por_que_importa"):
                add(f"- **Por qué importa:** {n['por_que_importa']}")
            if n.get("fuente"):
                add(f"- **Fuente:** {n['fuente']}")
            add("")
    else:
        add("_Sin novedades destacadas._")
        add("")

    _section_list(add, "## ✅ Recomendaciones", brief.get("recomendaciones", []))
    _section_list(add, "## 🔎 Para profundizar en NotebookLM", brief.get("para_profundizar", []))

    # Apéndice: índice completo de fuentes recolectadas (trazabilidad).
    add("## 🗂️ Índice de fuentes recolectadas")
    by_source: dict[str, list[Item]] = {}
    for it in items:
        by_source.setdefault(it.source, []).append(it)
    for source, group in sorted(by_source.items()):
        add(f"### {source.title()} ({len(group)})")
        for it in sorted(group, key=lambda i: i.relevance_score(), reverse=True):
            fecha = f" · {it.published[:10]}" if it.published else ""
            add(f"- [{it.title}]({it.url}) — _{it.source_name}_{fecha}")
        add("")

    add("---")
    add(f"_Total items nuevos: {len(items)}_")
    return "\n".join(lines)


def _section_list(add, header: str, values: list) -> None:
    add(header)
    if values:
        for v in values:
            add(f"- {v}")
    else:
        add("_Sin datos._")
    add("")
