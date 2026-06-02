"""Sincronización del reporte a Google Drive, para conectarlo a NotebookLM.

NotebookLM no expone una API pública de ingesta. El flujo soportado y oficial es:
subir los reportes a una carpeta de Google Drive y, en NotebookLM, agregar esa
carpeta/documentos como *fuentes* (Sources) del notebook. Este módulo sube el
markdown del día a la carpeta indicada por GDRIVE_FOLDER_ID usando una cuenta de
servicio (GOOGLE_APPLICATION_CREDENTIALS).

Si las credenciales no están configuradas, no falla: solo informa que el archivo
queda disponible localmente para subirlo manualmente.
"""
from __future__ import annotations

import logging
from pathlib import Path

from .config import SETTINGS

log = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def is_configured() -> bool:
    return bool(SETTINGS.google_credentials_path and SETTINGS.gdrive_folder_id)


def upload_report(path: Path) -> str | None:
    """Sube `path` (markdown) a la carpeta de Drive. Devuelve el fileId o None."""
    if not is_configured():
        log.info(
            "Google Drive no configurado (faltan GOOGLE_APPLICATION_CREDENTIALS o "
            "GDRIVE_FOLDER_ID). El reporte queda en %s para subirlo manualmente a "
            "NotebookLM.",
            path,
        )
        return None

    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError:
        log.warning(
            "Faltan dependencias de Google (google-api-python-client, google-auth). "
            "Instálalas o sube el reporte manualmente."
        )
        return None

    try:
        creds = service_account.Credentials.from_service_account_file(
            SETTINGS.google_credentials_path, scopes=SCOPES
        )
        service = build("drive", "v3", credentials=creds, cache_discovery=False)

        # Convertir a Google Doc para que NotebookLM lo ingiera de forma robusta.
        metadata = {
            "name": path.stem,
            "parents": [SETTINGS.gdrive_folder_id],
            "mimeType": "application/vnd.google-apps.document",
        }
        media = MediaFileUpload(str(path), mimetype="text/markdown", resumable=False)
        created = (
            service.files()
            .create(body=metadata, media_body=media, fields="id, webViewLink")
            .execute()
        )
        file_id = created.get("id")
        log.info("Reporte subido a Drive: %s (%s)", file_id, created.get("webViewLink"))
        return file_id
    except Exception as exc:  # noqa: BLE001
        log.warning("Subida a Drive falló: %s", exc)
        return None
