"""Configuración central del agente Agrotech.

Toda la configuración sensible (API keys) se lee de variables de entorno para
que el agente degrade de forma elegante: si una key no está presente, esa
fuente simplemente se omite sin romper el resto del pipeline.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

# --- Rutas ---
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "agrotech_data"
REPORTS_DIR = DATA_DIR / "reports"          # reportes markdown diarios (repo inteligente)
RAW_DIR = DATA_DIR / "raw"                   # items crudos recolectados (json por día)

for _d in (DATA_DIR, REPORTS_DIR, RAW_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# --- Temática / palabras clave ---
# Se usan para filtrar resultados y construir queries de búsqueda.
TOPICS = [
    "agrotech",
    "agro tecnología",
    "agricultura inteligente",
    "smart farming",
    "precision agriculture",
    "agricultura de precisión",
    "soberanía alimentaria",
    "food sovereignty",
    "AgTech",
    "vertical farming",
    "agricultura regenerativa",
    "IoT agricultura",
    "drones agricultura",
    "biotecnología agrícola",
]

# Términos que, si aparecen, dan más relevancia al item (scoring simple).
RELEVANCE_KEYWORDS = [
    "agro", "agri", "farm", "crop", "cultivo", "cosecha", "siembra",
    "soil", "suelo", "irrigation", "riego", "drone", "satellite", "satélite",
    "sensor", "iot", "ai", "ia", "machine learning", "soberanía", "sovereignty",
    "regenerat", "vertical farm", "hidroponía", "hydroponic", "biotech",
    "fertiliz", "pesticid", "sustainab", "sostenib", "climate", "clima",
]

# --- Fuentes RSS de noticias (no requieren API key) ---
NEWS_RSS_FEEDS = [
    "https://www.agriculture.com/rss/all",
    "https://www.precisionag.com/feed/",
    "https://agfundernews.com/feed",
    "https://www.futurefarming.com/feed/",
    "https://www.world-grain.com/rss/topic/542-technology",
    "https://www.agdaily.com/feed/",
    "https://news.google.com/rss/search?q=agrotech+OR+%22smart+agriculture%22+OR+%22agricultura+inteligente%22&hl=es-419&gl=US&ceid=US:es-419",
    "https://news.google.com/rss/search?q=%22food+sovereignty%22+OR+%22soberan%C3%ADa+alimentaria%22&hl=es-419&gl=US&ceid=US:es-419",
]

# --- Subreddits relevantes (lectura vía JSON público; no requiere key) ---
SUBREDDITS = [
    "agriculture",
    "farming",
    "agtech",
    "precisionag",
    "permaculture",
    "regenerative",
    "verticalfarming",
    "hydro",
]

# --- Búsquedas de YouTube (requiere YOUTUBE_API_KEY) ---
YOUTUBE_QUERIES = [
    "agrotech innovación",
    "smart agriculture technology",
    "agricultura de precisión",
    "vertical farming startup",
    "food sovereignty",
]

# --- Búsquedas de podcasts (iTunes Search API, sin key) ---
PODCAST_QUERIES = [
    "agtech",
    "agriculture technology",
    "agricultura",
    "farming future",
    "regenerative agriculture",
]


@dataclass
class Settings:
    """Configuración resuelta desde el entorno."""

    # API keys (opcionales)
    anthropic_api_key: str | None = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY"))
    youtube_api_key: str | None = field(default_factory=lambda: os.getenv("YOUTUBE_API_KEY"))
    newsapi_key: str | None = field(default_factory=lambda: os.getenv("NEWSAPI_KEY"))

    # Reddit (opcional: si está, usa API oficial; si no, JSON público)
    reddit_client_id: str | None = field(default_factory=lambda: os.getenv("REDDIT_CLIENT_ID"))
    reddit_client_secret: str | None = field(default_factory=lambda: os.getenv("REDDIT_CLIENT_SECRET"))

    # Google Drive (para NotebookLM)
    gdrive_folder_id: str | None = field(default_factory=lambda: os.getenv("GDRIVE_FOLDER_ID"))
    google_credentials_path: str | None = field(
        default_factory=lambda: os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    )

    # Modelo de Claude para los resúmenes
    claude_model: str = field(default_factory=lambda: os.getenv("CLAUDE_MODEL", "claude-opus-4-8"))

    # Límite de items por fuente (cortesía con APIs y costo de tokens)
    max_items_per_source: int = field(
        default_factory=lambda: int(os.getenv("AGROTECH_MAX_ITEMS", "15"))
    )

    # Días hacia atrás a considerar como "novedad"
    lookback_days: int = field(default_factory=lambda: int(os.getenv("AGROTECH_LOOKBACK_DAYS", "2")))

    user_agent: str = "agrotech-intel-agent/0.1 (https://github.com/diegoverstand/crm)"


SETTINGS = Settings()
