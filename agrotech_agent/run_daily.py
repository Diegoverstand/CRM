"""Orquestador del agente Agrotech: recolecta → deduplica → resume → reporta → sube.

Uso:
    python -m agrotech_agent.run_daily
    python -m agrotech_agent.run_daily --sources news,reddit
    python -m agrotech_agent.run_daily --no-drive
"""
from __future__ import annotations

import argparse
import logging
from datetime import date

from . import collectors, storage, drive_sync, notion_sync
from .report import build_markdown
from .summarizer import summarize


def run(
    sources: list[str] | None = None,
    push_to_drive: bool = True,
    push_to_notion: bool = True,
) -> dict:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    log = logging.getLogger("agrotech.run")
    today = date.today()

    log.info("== Agente Agrotech: corrida %s ==", today.isoformat())

    # 1. Recolectar
    all_items = collectors.collect_all(sources)
    log.info("Recolectados %d items en bruto.", len(all_items))

    # 2. Deduplicar contra corridas anteriores
    fresh = storage.dedupe_new(all_items)

    # 3. Guardar crudos
    if fresh:
        storage.save_raw(fresh, today)

    # 4. Resumir / analizar tendencias
    brief = summarize(fresh)

    # 5. Construir y guardar reporte
    markdown = build_markdown(brief, fresh, today)
    report_path = storage.save_report(markdown, today)

    # 6. Subir a Google Drive (NotebookLM)
    file_id = None
    if push_to_drive:
        file_id = drive_sync.upload_report(report_path)

    # 7. Publicar en Notion (base de datos consultable)
    notion_page_id = None
    if push_to_notion:
        notion_page_id = notion_sync.push_report(
            brief, fresh, title=f"Agrotech · {today.isoformat()}"
        )

    log.info(
        "== Listo. Reporte: %s | Drive: %s | Notion: %s ==",
        report_path,
        file_id,
        notion_page_id,
    )
    return {
        "report_path": str(report_path),
        "items_new": len(fresh),
        "items_total": len(all_items),
        "drive_file_id": file_id,
        "notion_page_id": notion_page_id,
        "brief": brief,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Agente de Inteligencia Agrotech")
    parser.add_argument(
        "--sources",
        help="Lista separada por comas: news,reddit,youtube,podcast. Por defecto todas.",
        default=None,
    )
    parser.add_argument("--no-drive", action="store_true", help="No subir a Google Drive.")
    parser.add_argument("--no-notion", action="store_true", help="No publicar en Notion.")
    args = parser.parse_args()

    sources = [s.strip() for s in args.sources.split(",")] if args.sources else None
    run(
        sources=sources,
        push_to_drive=not args.no_drive,
        push_to_notion=not args.no_notion,
    )


if __name__ == "__main__":
    main()
