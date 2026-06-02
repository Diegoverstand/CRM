# 🛠️ Guía de configuración — Agente de Inteligencia Agrotech

Sigue estos pasos para activar el agente al 100%. Todas las keys son opcionales:
el agente funciona con lo que tengas y omite lo que falte. Tiempo estimado: ~30 min.

> **Regla de oro:** ninguna key va en el código ni en git. Van en un archivo `.env`
> local (ya ignorado por git) o como *Secrets* del repositorio en GitHub.

---

## 0. Preparar el entorno local

```bash
git clone https://github.com/Diegoverstand/CRM.git
cd CRM
pip install -r requirements.txt
cp agrotech_agent/.env.example .env     # aquí pondrás las keys
```

Para cargar las variables en tu shell antes de correr el agente:

```bash
set -a && source .env && set +a
python -m agrotech_agent.run_daily
```

---

## 1. 🤖 Claude API (análisis con IA) — **la más importante**

Sin esta key el agente genera un resumen extractivo simple; con ella obtienes
resumen ejecutivo, tendencias, tecnologías y recomendaciones reales.

1. Entra a <https://console.anthropic.com> e inicia sesión.
2. Ve a **API Keys** → **Create Key**. Dale un nombre (ej. `agrotech-agent`).
3. Copia la key (empieza con `sk-ant-...`). **Solo se muestra una vez.**
4. En tu `.env`:
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   CLAUDE_MODEL=claude-opus-4-8
   ```
5. Asegúrate de tener saldo/créditos en **Plans & Billing**.

---

## 2. 🎥 YouTube Data API v3

1. Entra a <https://console.cloud.google.com> y crea (o elige) un proyecto.
2. Menú → **APIs & Services** → **Library** → busca **YouTube Data API v3** → **Enable**.
3. **APIs & Services** → **Credentials** → **Create Credentials** → **API key**.
4. (Recomendado) **Restrict key** → limita a *YouTube Data API v3*.
5. En tu `.env`:
   ```
   YOUTUBE_API_KEY=AIza...
   ```

> Cuota gratuita: 10.000 unidades/día (una búsqueda cuesta ~100). Suficiente
> para varias corridas diarias.

---

## 3. 👽 Reddit (OAuth — necesario en la nube)

Reddit bloquea el acceso anónimo desde servidores (HTTP 403). Para que funcione
en GitHub Actions necesitas una app OAuth.

1. Entra a <https://www.reddit.com/prefs/apps> (logueado).
2. Baja hasta **"are you a developer? create an app..."** → **create another app**.
3. Completa:
   - **name:** `agrotech-agent`
   - **type:** selecciona **script**
   - **redirect uri:** `http://localhost:8080` (no se usa, pero es obligatorio)
4. **Create app**. Verás:
   - El **client ID** (cadena corta bajo el nombre de la app).
   - El **secret** (campo `secret`).
5. En tu `.env`:
   ```
   REDDIT_CLIENT_ID=tu_client_id
   REDDIT_CLIENT_SECRET=tu_secret
   ```

---

## 4. 📝 Notion (base de datos consultable)

La base de datos **"Inteligencia Agrotech"** ya está creada:
`NOTION_DATABASE_ID = fff1c5d26c68477e8f93e9c7b7f9cda6`

Falta darle permiso de escritura a una integración:

1. Entra a <https://www.notion.com/my-integrations> → **New integration**.
   - Tipo: **Internal**. Asóciala a tu workspace.
   - Capacidades: marca **Insert content** y **Read content**.
2. **Save** → copia el **Internal Integration Token** (empieza con `secret_` o `ntn_`).
3. Abre la base de datos en Notion → menú **•••** (arriba a la derecha) →
   **Connections** → **Connect to** → elige tu integración.
4. En tu `.env`:
   ```
   NOTION_TOKEN=secret_...
   NOTION_DATABASE_ID=fff1c5d26c68477e8f93e9c7b7f9cda6
   ```

---

## 5. 📁 Google Drive → NotebookLM

Para que los reportes se suban a Drive y NotebookLM los ingiera.

### 5a. Crear la cuenta de servicio
1. En <https://console.cloud.google.com> (mismo proyecto del paso 2):
   **APIs & Services** → **Library** → habilita **Google Drive API**.
2. **APIs & Services** → **Credentials** → **Create Credentials** →
   **Service account**. Dale un nombre (ej. `agrotech-drive`) → **Create and continue** → **Done**.
3. Entra a la cuenta de servicio creada → pestaña **Keys** → **Add Key** →
   **Create new key** → **JSON** → se descarga un archivo `.json`.
4. Guarda ese archivo de forma segura (ej. `~/.config/agrotech/gcreds.json`).
5. **Copia el email** de la cuenta de servicio (algo como
   `agrotech-drive@tu-proyecto.iam.gserviceaccount.com`).

### 5b. Crear y compartir la carpeta de Drive
1. En Google Drive crea una carpeta, ej. **"Agrotech NotebookLM"**.
2. **Compártela** con el email de la cuenta de servicio (permiso **Editor**).
3. Abre la carpeta y copia el **ID** desde la URL:
   `https://drive.google.com/drive/folders/`**`ESTE_ES_EL_ID`**

### 5c. Configurar
```
GOOGLE_APPLICATION_CREDENTIALS=/ruta/a/gcreds.json
GDRIVE_FOLDER_ID=ESTE_ES_EL_ID
```

### 5d. Conectar a NotebookLM
1. Entra a <https://notebooklm.google.com> → **New notebook**.
2. **Add source** → **Google Drive** → selecciona la carpeta/documentos.
3. Cada día, vuelve a sincronizar la fuente para traer el reporte nuevo.

---

## 6. ✅ Probar todo junto

```bash
set -a && source .env && set +a
python -m agrotech_agent.run_daily
```

Deberías ver en los logs cuántos items recolectó cada fuente y dónde quedó el
reporte (`agrotech_data/reports/`). Si una fuente falla, el resto continúa.

Para ver el reporte en el dashboard:
```bash
streamlit run ai_studio_code.py
# → menú "8. Inteligencia Agrotech"
```

---

## 7. 🤖 Automatización diaria (GitHub Actions)

Para que corra solo cada día, carga las keys como **Secrets** del repositorio:

1. En GitHub: **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
2. Crea uno por cada variable:

   | Secret | Valor |
   |---|---|
   | `ANTHROPIC_API_KEY` | tu key de Anthropic |
   | `CLAUDE_MODEL` | `claude-opus-4-8` |
   | `YOUTUBE_API_KEY` | tu key de YouTube |
   | `REDDIT_CLIENT_ID` | client id de Reddit |
   | `REDDIT_CLIENT_SECRET` | secret de Reddit |
   | `NOTION_TOKEN` | token de la integración Notion |
   | `NOTION_DATABASE_ID` | `fff1c5d26c68477e8f93e9c7b7f9cda6` |
   | `GDRIVE_FOLDER_ID` | id de la carpeta de Drive |
   | `GOOGLE_CREDENTIALS_JSON` | **todo el contenido** del archivo `gcreds.json` |

3. El workflow `.github/workflows/agrotech-daily.yml` ya está configurado para
   leerlos y correr a diario (11:00 UTC). Puedes lanzarlo manualmente desde la
   pestaña **Actions** → **Agrotech Daily Intelligence** → **Run workflow**.

---

## Resumen de variables

| Variable | Para qué | Imprescindible |
|---|---|---|
| `ANTHROPIC_API_KEY` | Análisis con IA | ⭐ Muy recomendado |
| `YOUTUBE_API_KEY` | Fuente YouTube | Para YouTube |
| `REDDIT_CLIENT_ID` / `_SECRET` | Reddit en la nube | Para Reddit en CI |
| `NOTION_TOKEN` / `NOTION_DATABASE_ID` | Salida a Notion | Para Notion |
| `GOOGLE_APPLICATION_CREDENTIALS` / `GDRIVE_FOLDER_ID` | NotebookLM vía Drive | Para NotebookLM |
| `NEWSAPI_KEY` | Más noticias (opcional) | No (RSS ya funciona) |

> Noticias (RSS) y Podcasts funcionan **sin ninguna key**.
