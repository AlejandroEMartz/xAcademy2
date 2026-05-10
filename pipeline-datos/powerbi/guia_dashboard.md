# Guía para Crear Dashboard en Power BI

## Paso 1: Conectar al Excel Exportado

1. Abrir Power BI Desktop.
2. **Obtener datos** → **Excel** → seleccionar `output/<nombre>_analisis.xlsx`.
3. Marcar todas las hojas: `Datos_Limpios`, `Estadisticas`, `Perfil`, `Outliers`, `Correlacion_Pearson`, `Correlacion_Spearman`.
4. Clic en **Transformar datos**, verificar tipos, **Cerrar y aplicar**.

## Paso 2: Tabla de Fechas (recomendado)

```dax
Calendario = CALENDAR(MIN(Datos_Limpios[fecha]), MAX(Datos_Limpios[fecha]))
Año = YEAR(Calendario[Date])
Mes = MONTH(Calendario[Date])
Nombre_Mes = FORMAT(Calendario[Date], "MMMM", "es-ES")
Trimestre = "T" & QUARTER(Calendario[Date])
```

Crear relación: `Calendario[Date]` → `Datos_Limpios[fecha]`.

## Paso 3: Visualizaciones Recomendadas

| Visual | Tipo | Campos |
|--------|------|--------|
| KPI Cards | Tarjeta | Total Ventas, Margen Bruto %, Ticket Promedio |
| Evolución temporal | Gráfico de líneas | fecha → Total Ventas + Promedio Móvil 3m |
| Ventas por producto | Barras agrupadas | producto → Total Ventas |
| Por región | Treemap | region → Total Ventas |
| Clusters | Dispersión | PC1 vs PC2, leyenda = cluster |
| Correlaciones | Matriz | Variable → valores con formato condicional |
| Outliers | Tabla | hoja Outliers |

## Paso 4: Layout (1280×720 px)

```
┌──────────────────────────────────────────────────────────┐
│  FILTROS (izq 200px)  │  TÍTULO                          │
│  Año / Región /       ├──────────────────────────────────┤
│  Producto / Vendedor  │  KPI CARDS                       │
│                       ├──────────────────────────────────┤
│                       │  Líneas (temporal) │ Barras       │
│                       ├──────────────────────────────────┤
│                       │  Scatter (cluster) │ Treemap      │
└──────────────────────────────────────────────────────────┘
```

**Paleta:** `#1F4E79` (principal) · `#2E75B6` · `#ED7D31` (acento) · `#70AD47` (positivo)

## Paso 5: Páginas del Dashboard

| Página | Contenido |
|--------|-----------|
| 1. Resumen Ejecutivo | KPIs, tendencia, top productos |
| 2. Análisis de Ventas | Región, vendedor, categoría |
| 3. Calidad | Outliers, perfil, distribuciones |
| 4. Estadísticas | Correlaciones, estadísticas descriptivas |
| 5. Clustering | Scatter PCA con clusters |
