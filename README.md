# Co-Creation Q1 2027 · Planner de activaciones de tráfico

App Streamlit con el calendario **SS27 Q1 Co-Creation** (LAM, Argentina, Brasil, Chile, Colombia, México y Perú) para que los equipos de tráfico (**SEO**, **Performance Media** y **CRM**) elijan qué estrategias activan en cada campaña, y descarguen el resultado como **PNG**, **PDF** o **CSV**.

## Qué hace

| Pestaña | Para qué |
|---|---|
| 📅 Calendario | Vista semanal (W53–W13) por prioridad P1/P2/P3, coloreada por categoría como en el PPT. Cada campaña muestra badges con cuántas acciones activa cada equipo (pasa el cursor para ver el detalle). |
| ✍️ Activar estrategias | Eliges mercado + equipo, buscas la campaña y marcas las acciones. Guardar reemplaza lo que tu equipo tenía en esa campaña. También ves lo que ya cargaron los otros equipos. |
| 👥 Plan de mi equipo | Tabla con todo lo que cargó tu equipo en el mercado y un conteo por acción. |
| 📥 Resumen y descarga | Matriz campaña × equipo, con filtros, y descarga del calendario en **PNG**, **PDF** (calendario + tabla de detalle) o **CSV**. |

### Acciones disponibles

- **SEO**: Full On-site optimization (H1, Title, Metadescription, ATF, BTF, Linkstacks), H1, Title, Metadescription, ATF, BTF, In App Event, ASO, Backlinks, Linkstacks, Quicklinks.
- **Performance Media**: Social – Meta, Social – TikTok, Google Ads – Search, Google Ads – PMax, Google Ads – Demand Gen, RankMyApp (RMA), RocketLab (RL), Affiliates (con sus formatos).
- **CRM**: NSL, Push Notification, WhatsApp, App Inbox, In App Message.

Las listas se editan en [`core/catalog.py`](core/catalog.py).

## Correr en local

```bash
pip install -r requirements.txt
streamlit run app.py
```

Por defecto el plan se guarda en `data/plan.db` (SQLite local).

## Uso compartido (Streamlit Community Cloud + Google Sheets)

En Streamlit Cloud el disco no es persistente, así que para que todos los equipos carguen sobre la misma base usa Google Sheets:

1. Crea una Google Sheet vacía y una *service account* en Google Cloud (con la API de Google Sheets habilitada).
2. Comparte la hoja con el `client_email` de la service account (permiso de Editor).
3. Copia `.streamlit/secrets.example.toml` en los *Secrets* de la app (o en `.streamlit/secrets.toml` en local) y completa los datos.

Si la sección `[gsheets]` existe, la app la usa automáticamente (lo verás en la barra lateral: *Almacenamiento: Google Sheets*).

## Actualizar el calendario (nuevo trimestre o nueva versión del PPT)

```bash
python scripts/extract_from_pptx.py "Calendario Co-Creation Q2 2027.pptx"
```

El script lee cada slide `SS27 Q1 <mercado> digital calendar`, detecta semana (por columna), prioridad (por banda) y categoría (por color de la leyenda) y regenera `data/campaigns.csv`. Si cambian las semanas del trimestre, ajusta `WEEKS`, `WEEK_LABELS` y `MONTHS` en `core/catalog.py`.

> Colombia trae tres versiones del calendario en el PPT; se toma la primera.

## Estructura

```
app.py                     # UI Streamlit
core/catalog.py            # semanas, categorías, equipos y acciones
core/storage.py            # SQLite local o Google Sheets
core/export.py             # PNG / PDF con matplotlib
data/campaigns.csv         # campañas extraídas del PPT (390 en 7 mercados)
scripts/extract_from_pptx.py
```
