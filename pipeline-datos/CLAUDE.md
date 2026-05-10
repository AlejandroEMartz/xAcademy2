# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Proyecto

Pipeline automático de análisis de datos que procesa cualquier CSV y genera:
- Análisis estadístico completo (descriptivo, inferencial, bivariado)
- Detección de outliers, clustering KMeans y reducción PCA
- Exportación a Excel multi-hoja lista para Power BI
- Guías y medidas DAX para dashboards

## Arquitectura

```
pipeline-datos/
├── scraper/                # Módulo de web scraping
│   ├── __init__.py
│   ├── config.py           # Schemas de configuración (dataclasses)
│   ├── html_scraper.py     # Scraper HTML (BeautifulSoup + requests)
│   ├── api_scraper.py      # Scraper REST API con paginación y auth
│   └── cleaner.py          # Limpieza automática de datos scrapeados
├── configs/                # Configs JSON de scrapers de ejemplo
│   ├── ecommerce_ejemplo.json    # HTML — books.toscrape.com
│   ├── api_ejemplo.json          # API sin auth — jsonplaceholder
│   └── api_paginada_ejemplo.json # API paginada — reqres.in
├── pipeline/               # Módulos del pipeline (importar desde aquí)
│   ├── __init__.py
│   ├── loader.py           # Carga CSV con auto-detección
│   ├── profiler.py         # Perfil de datos y calidad
│   ├── analysis.py         # Estadísticas y correlaciones
│   ├── analytics.py        # Outliers, clustering, PCA, tendencias
│   └── exporter.py         # Excel, CSV limpio, reporte TXT
├── data/                   # Datos de entrada
│   └── sample.csv          # CSV de muestra (200 filas, ventas)
├── output/                 # Salida generada por el pipeline (gitignore)
├── powerbi/                # Documentación para Power BI
│   ├── guia_dashboard.md   # Guía paso a paso para Power BI
│   └── medidas_dax.md      # Biblioteca de medidas DAX
├── run_scraper.py          # CLI del scraper
├── run_pipeline.py         # CLI del pipeline de análisis
├── requirements.txt        # Dependencias Python
└── CLAUDE.md               # Este archivo
```

## Comandos Principales

### Instalación de dependencias
```bash
pip install -r requirements.txt
```

### Scraping → CSV → Pipeline (flujo completo en un comando)
```bash
# HTML scraping (books.toscrape.com de ejemplo)
python run_scraper.py --config configs/ecommerce_ejemplo.json --pipeline

# API REST pública
python run_scraper.py --config configs/api_paginada_ejemplo.json --pipeline

# Solo scraping, sin pipeline
python run_scraper.py --config configs/ecommerce_ejemplo.json

# Overridear output
python run_scraper.py --config configs/ecommerce_ejemplo.json --output data/mis_datos.csv
```

### Ejecutar el pipeline completo
```bash
# Con el CSV de muestra
python run_pipeline.py --input data/sample.csv --output output/

# Con columna objetivo para análisis bivariado
python run_pipeline.py --input data/sample.csv --output output/ --target precio_unitario

# Con separador y encoding explícitos
python run_pipeline.py --input mi_archivo.csv --output output/ --sep ";" --encoding "latin-1"

# Especificar número de clusters
python run_pipeline.py --input data/sample.csv --output output/ --clusters 4
```

### Usar los módulos en código propio
```python
from pipeline.loader import cargar_csv, clasificar_columnas
from pipeline.profiler import perfil_completo, reporte_calidad
from pipeline.analysis import estadisticas_descriptivas, matriz_correlacion
from pipeline.analytics import detectar_outliers, clustering_kmeans
from pipeline.exporter import exportar_excel_multisheet

df = cargar_csv("mi_archivo.csv")
tipos = clasificar_columnas(df)
stats = estadisticas_descriptivas(df, tipos["numericas"])
```

## Módulo de Scraping

### `scraper/config.py`
Define los schemas con `@dataclass`:
- **`ScraperConfig`** – config raíz (name, type, base_url, pagination, rate_limit, auth, fields).
- **`PaginationConfig`** – tipo de paginación: `none | query_param | path | offset | cursor | next_link`.
- **`RateLimitConfig`** – `requests_per_second`, `min_delay`, `max_delay`.
- **`SelectorField`** – selector CSS + atributo + transform para HTML.
- **`AuthConfig`** – `none | bearer | api_key | basic` con env_var.
- **`ScraperConfig.from_json(path)`** – carga config desde archivo JSON.

### `scraper/html_scraper.py`
- Verifica `robots.txt` antes de cada request (cachea por dominio).
- Rota User-Agents entre 4 strings comunes.
- Maneja `429 Too Many Requests` con `Retry-After`.
- Soporta paginación: `query_param`, `path`, `next_link`, `none`.
- **`HTMLScraper(config).scrape()`** → `pd.DataFrame`.

### `scraper/api_scraper.py`
- Soporta auth: `bearer`, `api_key` (header o query param), `basic`, `none`.
- Paginación: `page/query_param`, `offset`, `cursor`, `none`.
- Extracción de campos con dot-notation (`"data.items.0.name"`).
- **`APIScraper(config).scrape()`** → `pd.DataFrame`.

### `scraper/cleaner.py`
- **`inferir_y_limpiar(df)`** – auto-detecta si cada columna es numérica (con símbolos de moneda), fecha o texto y aplica la limpieza correspondiente.
- **`limpiar_numeros(serie)`**, **`limpiar_fechas(serie)`**, **`limpiar_texto(serie)`** – funciones individuales reutilizables.

### Formato del JSON de configuración
```json
{
  "name": "mi_scraper",
  "type": "html",
  "base_url": "https://ejemplo.com/productos",
  "output_file": "data/productos.csv",
  "container_selector": "div.producto",
  "fields": {
    "nombre": { "selector": "h2.titulo", "attribute": "text" },
    "precio": { "selector": "span.precio", "attribute": "text", "transform": "strip" },
    "url":    { "selector": "a.link",    "attribute": "href" }
  },
  "pagination": { "type": "query_param", "param": "pagina", "start": 1, "max_pages": 10 },
  "rate_limit":  { "min_delay": 1.5, "max_delay": 3.0 }
}
```

## Módulos y sus Responsabilidades

### `pipeline/loader.py`
- **`cargar_csv(ruta, sep, encoding)`** – Detecta encoding con `chardet`, detecta separador probando `,;|\t`, carga con `pandas`.
- **`clasificar_columnas(df)`** – Clasifica columnas en `numericas`, `categoricas`, `fechas`. Intenta parsear columnas object como fechas.
- **`resumen_carga(df, tipos)`** – Imprime tabla `rich` con info de cada columna.

### `pipeline/profiler.py`
- **`perfil_completo(df)`** – DataFrame con dtype, nulls, uniques, ejemplo por columna.
- **`reporte_calidad(df)`** – Dict con métricas de calidad y score 0-100.
- **`imprimir_perfil(df)`** – Pretty-print del perfil con `rich`.

### `pipeline/analysis.py`
- **`estadisticas_descriptivas(df, numericas)`** – `describe()` extendido: skewness, kurtosis, CV, IQR, outliers_iqr.
- **`analisis_categoricas(df, categoricas)`** – value_counts, mode, cardinalidad, entropía de Shannon.
- **`test_normalidad(df, numericas)`** – Shapiro-Wilk (n<5000) o KS test.
- **`matriz_correlacion(df, numericas)`** – Pearson y Spearman.
- **`analisis_bivariado(df, numericas, target)`** – Correlación de cada feature vs target.

### `pipeline/analytics.py`
- **`detectar_outliers(df, numericas)`** – IQR + Z-score, añade columnas booleanas.
- **`resumen_outliers(df, numericas)`** – Conteo de outliers por columna y método.
- **`analisis_tendencia(df, col_fecha, col_valor)`** – Resampleo mensual + rolling mean 3m + dirección de tendencia.
- **`clustering_kmeans(df, numericas, n_clusters)`** – StandardScaler + KMeans, devuelve labels.
- **`reduccion_pca(df, numericas, n_components)`** – StandardScaler + PCA, devuelve (df_pca, varianza_explicada).

### `pipeline/exporter.py`
- **`exportar_excel_multisheet(...)`** – Excel con 6 hojas formateadas (headers azules, filas alternadas, columnas auto-ajustadas).
- **`exportar_csv_limpio(df, ruta)`** – CSV UTF-8 sin índice.
- **`generar_reporte_txt(df, calidad, stats, ruta)`** – Reporte de texto plano.

## Flujo de Datos Completo

```
[Fuente web / API]
    ↓ run_scraper.py
    ↓ scraper/html_scraper.py  o  scraper/api_scraper.py
    ↓ scraper/cleaner.inferir_y_limpiar()
data/<nombre>.csv
    ↓ run_pipeline.py
CSV Input
    ↓ loader.cargar_csv()
DataFrame
    ↓ loader.clasificar_columnas()
tipos = {numericas, categoricas, fechas}
    ↓
profiler.perfil_completo()  →  perfil_df
profiler.reporte_calidad()  →  calidad_dict
    ↓
analysis.estadisticas_descriptivas()  →  stats_df
analysis.analisis_categoricas()       →  cat_dict
analysis.test_normalidad()            →  normalidad_df
analysis.matriz_correlacion()         →  (pearson_df, spearman_df)
analysis.analisis_bivariado()         →  bivariado_df
    ↓
analytics.detectar_outliers()         →  df_con_flags
analytics.resumen_outliers()          →  outliers_resumen_df
analytics.analisis_tendencia()        →  tendencia_df
analytics.clustering_kmeans()         →  cluster_labels (Series)
analytics.reduccion_pca()             →  (pca_df, varianza_explicada)
    ↓
exporter.exportar_excel_multisheet()  →  output/<stem>_analisis.xlsx
exporter.exportar_csv_limpio()        →  output/<stem>_limpio.csv
exporter.generar_reporte_txt()        →  output/<stem>_reporte.txt
```

## Dependencias Clave

| Librería | Uso |
|----------|-----|
| `requests` | HTTP para scraping HTML y API |
| `beautifulsoup4` + `lxml` | Parsing HTML |
| `pandas` | Manipulación de datos |
| `numpy` | Cálculos numéricos |
| `scipy` | Tests estadísticos (Shapiro-Wilk, KS, Pearson, Spearman) |
| `scikit-learn` | KMeans, PCA, StandardScaler |
| `chardet` | Detección automática de encoding |
| `openpyxl` | Escritura y formato de Excel |
| `rich` | Output formateado en terminal |

## Convenciones de Código

- Todas las funciones usan type hints (`from __future__ import annotations`).
- Los nombres de función y variable están en español (nomenclatura del dominio).
- Los docstrings están en inglés (convención técnica).
- Se usa `pathlib.Path` para todas las rutas de archivo.
- Las funciones de los módulos no tienen side effects (excepto `imprimir_*` y `resumen_*`).

## Errores Comunes y Soluciones

### `chardet` detecta encoding incorrecto
→ Pasar `--encoding utf-8` o `--encoding latin-1` explícitamente.

### KMeans falla por pocas filas
→ Reducir `--clusters` a un valor menor que el número de filas sin nulos.

### Excel falla con columnas de fecha con timezone
→ El exporter convierte automáticamente tz-aware datetimes a tz-naive antes de exportar.

### El pipeline no detecta columnas de fecha
→ Verificar que el formato de fecha sea `YYYY-MM-DD`, `DD/MM/YYYY` o ISO 8601.
→ Si el formato es inusual, convertir manualmente: `df['fecha'] = pd.to_datetime(df['fecha'], format='%d-%b-%Y')`.

## Extensión del Pipeline

Para agregar un nuevo módulo de análisis:
1. Crear `pipeline/nuevo_modulo.py` con las funciones necesarias.
2. Importar en `run_pipeline.py` y añadir el step al flujo.
3. Si genera un DataFrame nuevo, añadirlo a `exportar_excel_multisheet()` como nueva hoja.
4. Documentar en este CLAUDE.md.
