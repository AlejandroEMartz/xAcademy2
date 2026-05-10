"""
run_pipeline.py
---------------
CLI orchestrator for the data analysis pipeline.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, MofNCompleteColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich import box

from pipeline.loader import cargar_csv, clasificar_columnas, resumen_carga
from pipeline.profiler import perfil_completo, reporte_calidad, imprimir_perfil
from pipeline.analysis import estadisticas_descriptivas, analisis_categoricas, test_normalidad, matriz_correlacion, analisis_bivariado
from pipeline.analytics import detectar_outliers, resumen_outliers, analisis_tendencia, clustering_kmeans, reduccion_pca
from pipeline.exporter import exportar_excel_multisheet, exportar_csv_limpio, generar_reporte_txt

console = Console()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="run_pipeline", description="Pipeline automático de análisis estadístico de CSVs.")
    parser.add_argument("--input", "-i", required=True, metavar="RUTA_CSV")
    parser.add_argument("--output", "-o", default="output/", metavar="CARPETA")
    parser.add_argument("--target", "-t", default=None, metavar="COLUMNA")
    parser.add_argument("--clusters", "-k", type=int, default=3, metavar="N")
    parser.add_argument("--sep", default=None)
    parser.add_argument("--encoding", default=None)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.mkdir(parents=True, exist_ok=True)

    stem = input_path.stem
    excel_path = output_path / f"{stem}_analisis.xlsx"
    csv_path = output_path / f"{stem}_limpio.csv"
    txt_path = output_path / f"{stem}_reporte.txt"

    console.print(Panel.fit(
        "[bold cyan]Pipeline de Análisis de Datos[/bold cyan]\n"
        f"[dim]Input:[/dim] {input_path}\n[dim]Output:[/dim] {output_path}",
        border_style="cyan",
    ))

    t_start = time.time()
    steps = ["Cargando CSV", "Clasificando columnas", "Profiling", "Estadísticas descriptivas",
             "Análisis categóricas", "Test normalidad", "Correlación", "Outliers", "KMeans", "PCA", "Exportando"]

    progress = Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                        BarColumn(), TaskProgressColumn(), MofNCompleteColumn(), TimeElapsedColumn(), console=console)
    metrics: dict = {}

    with progress:
        task = progress.add_task("[cyan]Ejecutando pipeline...", total=len(steps))

        progress.update(task, description="[cyan]Cargando CSV")
        df = cargar_csv(input_path, sep=args.sep, encoding=args.encoding)
        metrics["filas"] = len(df); metrics["columnas"] = len(df.columns)
        progress.advance(task)

        progress.update(task, description="[cyan]Clasificando columnas")
        tipos = clasificar_columnas(df)
        numericas = tipos["numericas"]; categoricas = tipos["categoricas"]; fechas = tipos["fechas"]
        progress.advance(task)

        progress.update(task, description="[cyan]Profiling")
        perfil_df = perfil_completo(df)
        calidad = reporte_calidad(df)
        metrics["score_calidad"] = calidad["score_calidad"]
        progress.advance(task)

        progress.update(task, description="[cyan]Estadísticas descriptivas")
        stats_df = estadisticas_descriptivas(df, numericas)
        progress.advance(task)

        progress.update(task, description="[cyan]Análisis categóricas")
        analisis_categoricas(df, categoricas)
        progress.advance(task)

        progress.update(task, description="[cyan]Test normalidad")
        normalidad_df = test_normalidad(df, numericas)
        progress.advance(task)

        progress.update(task, description="[cyan]Correlación")
        pearson_df, spearman_df = matriz_correlacion(df, numericas)
        bivariado_df = analisis_bivariado(df, numericas, target=args.target)
        progress.advance(task)

        progress.update(task, description="[cyan]Outliers")
        df_outliers_full = detectar_outliers(df, numericas)
        outliers_resumen = resumen_outliers(df, numericas)
        progress.advance(task)

        progress.update(task, description="[cyan]KMeans")
        cluster_labels = pd.Series([], dtype=int)
        if len(numericas) >= 2:
            cluster_labels = clustering_kmeans(df, numericas, n_clusters=args.clusters)
            df["cluster"] = cluster_labels
        progress.advance(task)

        progress.update(task, description="[cyan]PCA")
        pca_df = pd.DataFrame(); varianza_explicada = []
        if len(numericas) >= 2:
            pca_df, varianza_explicada = reduccion_pca(df, numericas, n_components=2)
        tendencia_df = pd.DataFrame()
        if fechas and numericas:
            tendencia_df = analisis_tendencia(df, fechas[0], numericas[0])
        progress.advance(task)

        progress.update(task, description="[cyan]Exportando")
        exportar_excel_multisheet(df=df, stats_df=stats_df, perfil_df=perfil_df,
                                  outliers_df=outliers_resumen if not outliers_resumen.empty else pd.DataFrame(),
                                  correlaciones=(pearson_df, spearman_df), ruta_salida=excel_path)
        exportar_csv_limpio(df, csv_path)
        generar_reporte_txt(df, calidad, stats_df, txt_path)
        progress.advance(task)

    console.print()
    resumen_carga(df, tipos)
    imprimir_perfil(df)

    t_elapsed = time.time() - t_start
    summary = Table(title="[bold cyan]Resumen Final[/bold cyan]", box=box.ROUNDED, header_style="bold magenta", show_lines=True)
    summary.add_column("Métrica", style="cyan", min_width=30)
    summary.add_column("Valor", justify="right", min_width=15)
    for label, value in [
        ("Filas", f"{len(df):,}"), ("Columnas", str(len(df.columns))),
        ("Score de calidad", f"{calidad['score_calidad']:.1f} / 100"),
        ("Tiempo", f"{t_elapsed:.2f}s"),
        ("Excel", str(excel_path)), ("CSV limpio", str(csv_path)), ("Reporte TXT", str(txt_path)),
    ]:
        summary.add_row(label, value)
    console.print(summary)
    console.print(Panel.fit("[bold green]Pipeline completado exitosamente[/bold green]", border_style="green"))


if __name__ == "__main__":
    main()
