# 🌾 Agente de Inteligencia Agrotech

Agente que rastrea **internet, RSS, noticias, YouTube, podcasts y Reddit** sobre
**agrotecnología, agricultura inteligente, agtech y soberanía alimentaria**,
genera un **reporte diario** (novedades, tendencias, tecnologías y
recomendaciones) y mantiene un **repositorio inteligente** de documentos listo
para conectarse a **NotebookLM** vía Google Drive.

## Arquitectura

```
agrotech_agent/
├── config.py            # temas, keywords, feeds, subreddits, settings (env vars)
├── collectors/
│   ├── rss_news.py      # noticias vía RSS (+ NewsAPI opcional)
│   ├── reddit.py        # subreddits vía JSON público (sin key)
│   ├── youtube.py       # YouTube Data API v3 (+ transcripciones)
│   └── podcasts.py      # descubre podcasts (iTunes) y parsea sus feeds
├── summarizer.py        # resumen y tendencias con Claude API (fallback extractivo)
├── report.py            # arma el markdown diario
├── storage.py           # dedup + crudos + reportes (repo inteligente local)
├── drive_sync.py        # sube el reporte a Google Drive (para NotebookLM)
├── notion_sync.py       # publica el reporte en una base de datos Notion
└── run_daily.py         # orquestador: recolecta→dedup→resume→reporta→sube
```

Los datos se guardan en `agrotech_data/` (ignorado por git):
- `agrotech_data/raw/AAAA-MM-DD.json` — items crudos del día.
- `agrotech_data/reports/agrotech-report-AAAA-MM-DD.md` — reporte diario.
- `agrotech_data/seen_index.json` — índice de deduplicación.

## Uso

```bash
pip install -r requirements.txt
cp agrotech_agent/.env.example .env      # y completa las keys que tengas
set -a && source .env && set +a          # cargar variables al shell

# Corrida completa (todas las fuentes):
python -m agrotech_agent.run_daily

# Solo algunas fuentes / sin subir a Drive:
python -m agrotech_agent.run_daily --sources news,reddit --no-drive
```

El agente **degrada de forma elegante**: sin `ANTHROPIC_API_KEY` usa un resumen
extractivo; sin `YOUTUBE_API_KEY` omite YouTube; sin credenciales de Drive deja
el reporte local para subirlo a mano. Nada rompe el pipeline.

## Nota sobre Reddit

Reddit bloquea su endpoint JSON anónimo desde IPs de datacenter/cloud (HTTP 403),
por lo que **en GitHub Actions / servidores debes configurar OAuth**: crea una app
en https://www.reddit.com/prefs/apps (tipo *script*) y define `REDDIT_CLIENT_ID` y
`REDDIT_CLIENT_SECRET`. Sin ellas, el agente intenta el JSON público (funciona en
muchas IPs locales) y, si falla, omite Reddit sin romper el resto.

## Salida a Notion (opcional)

Crea una integración interna en https://www.notion.com/my-integrations, copia su
token a `NOTION_TOKEN`, crea una base de datos (con una propiedad de título),
compártela con la integración y pon su ID en `NOTION_DATABASE_ID`. Cada corrida
crea una página por reporte. Desactívalo con `--no-notion`.

## Conectar a NotebookLM

NotebookLM no tiene API pública de ingesta. El flujo soportado:

1. Crea una carpeta en Google Drive y copia su **ID** a `GDRIVE_FOLDER_ID`.
2. Crea una **cuenta de servicio** en Google Cloud, descarga el JSON y apunta
   `GOOGLE_APPLICATION_CREDENTIALS` a ese archivo. Comparte la carpeta de Drive
   con el email de la cuenta de servicio.
3. El agente sube cada reporte como Google Doc a esa carpeta.
4. En NotebookLM, crea un notebook y agrega esa carpeta/documentos como
   **fuentes** (Sources). Cada día tendrás el reporte fresco como contexto.

## Automatización diaria

Incluido en `.github/workflows/agrotech-daily.yml` (cron diario). Configura las
keys como *secrets* del repositorio. También puedes usar un `cron` local:

```cron
0 7 * * *  cd /ruta/al/repo && /usr/bin/python -m agrotech_agent.run_daily >> agrotech.log 2>&1
```

## Dashboard

El módulo **"8. Inteligencia Agrotech"** en la app Streamlit (`ai_studio_code.py`)
muestra el último reporte y permite navegar el histórico.
