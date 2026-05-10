# Pipeline de Análisis de Datos para Power BI

Herramienta de análisis automático de datos en CSV que genera estadísticas completas y exporta resultados listos para dashboards en Power BI.

## Inicio Rápido

```bash
pip install -r requirements.txt
python run_pipeline.py --input data/sample.csv --output output/
```

## Uso del Scraper

```bash
# HTML scraping
python run_scraper.py --config configs/ecommerce_ejemplo.json --pipeline

# API REST
python run_scraper.py --config configs/api_paginada_ejemplo.json --pipeline
```

## Estructura

```
pipeline-datos/
├── pipeline/          # Módulos de análisis
├── scraper/           # Módulos de web scraping
├── configs/           # Configs JSON de scrapers
├── data/sample.csv    # CSV de muestra (200 filas)
├── output/            # Salida generada (gitignore)
├── powerbi/           # Guía y medidas DAX
├── run_pipeline.py    # CLI del pipeline
└── run_scraper.py     # CLI del scraper
```

## Salidas

| Archivo | Descripción |
|---------|-------------|
| `<stem>_analisis.xlsx` | Excel 6 hojas: datos, estadísticas, perfil, outliers, correlaciones |
| `<stem>_limpio.csv` | CSV limpio UTF-8 |
| `<stem>_reporte.txt` | Reporte de texto |

Ver `powerbi/guia_dashboard.md` y `powerbi/medidas_dax.md` para integración con Power BI.
