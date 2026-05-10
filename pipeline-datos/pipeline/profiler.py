"""
profiler.py
-----------
Data profiling module: per-column profile, data quality report, and rich printing.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
from rich.console import Console
from rich.table import Table
from rich import box

console = Console()


def perfil_completo(df: pd.DataFrame) -> pd.DataFrame:
    registros: list[dict[str, Any]] = []

    for col in df.columns:
        serie = df[col]
        n_total = len(serie)
        n_nulos = int(serie.isna().sum())
        pct_nulos = round(n_nulos / n_total * 100, 2) if n_total > 0 else 0.0
        n_unicos = int(serie.nunique(dropna=True))
        pct_unicos = round(n_unicos / n_total * 100, 2) if n_total > 0 else 0.0
        no_nulos = serie.dropna()
        ejemplo = str(no_nulos.iloc[0]) if len(no_nulos) > 0 else "N/A"
        if len(ejemplo) > 50:
            ejemplo = ejemplo[:47] + "..."

        registros.append({
            "columna": col,
            "dtype": str(serie.dtype),
            "n_nulos": n_nulos,
            "pct_nulos": pct_nulos,
            "n_unicos": n_unicos,
            "pct_unicos": pct_unicos,
            "ejemplo": ejemplo,
        })

    return pd.DataFrame(registros).set_index("columna")


def reporte_calidad(df: pd.DataFrame) -> dict[str, Any]:
    total_filas = len(df)
    total_columnas = len(df.columns)
    filas_duplicadas = int(df.duplicated().sum())
    pct_duplicadas = round(filas_duplicadas / total_filas * 100, 2) if total_filas > 0 else 0.0

    columnas_100pct_nulos = [col for col in df.columns if df[col].isna().all()]

    total_celdas = total_filas * total_columnas
    total_nulos = int(df.isna().sum().sum())
    pct_nulos_global = total_nulos / total_celdas * 100 if total_celdas > 0 else 0

    penalizacion_nulos = min(40.0, pct_nulos_global * 2)
    penalizacion_duplicados = min(30.0, pct_duplicadas * 3)
    penalizacion_columnas_vacias = min(30.0, len(columnas_100pct_nulos) / max(total_columnas, 1) * 100)

    score_calidad = max(
        0.0,
        round(100 - penalizacion_nulos - penalizacion_duplicados - penalizacion_columnas_vacias, 1),
    )

    return {
        "total_filas": total_filas,
        "total_columnas": total_columnas,
        "filas_duplicadas": filas_duplicadas,
        "pct_duplicadas": pct_duplicadas,
        "columnas_100pct_nulos": columnas_100pct_nulos,
        "score_calidad": score_calidad,
    }


def imprimir_perfil(df: pd.DataFrame) -> None:
    perfil = perfil_completo(df)

    table = Table(
        title="[bold cyan]Perfil de Datos[/bold cyan]",
        box=box.ROUNDED,
        header_style="bold blue",
        show_lines=True,
    )
    table.add_column("Columna", style="cyan", no_wrap=True, min_width=15)
    table.add_column("Dtype", justify="center", min_width=10)
    table.add_column("Nulos", justify="right")
    table.add_column("% Nulos", justify="right")
    table.add_column("Únicos", justify="right")
    table.add_column("% Únicos", justify="right")
    table.add_column("Ejemplo", overflow="fold", min_width=15)

    for col_name, row in perfil.iterrows():
        pct_nulos = float(row["pct_nulos"])
        nulos_color = "red" if pct_nulos > 30 else ("yellow" if pct_nulos > 5 else "green")

        table.add_row(
            str(col_name),
            str(row["dtype"]),
            str(int(row["n_nulos"])),
            f"[{nulos_color}]{pct_nulos:.1f}%[/{nulos_color}]",
            str(int(row["n_unicos"])),
            f"{float(row['pct_unicos']):.1f}%",
            str(row["ejemplo"]),
        )

    console.print(table)

    calidad = reporte_calidad(df)
    score = calidad["score_calidad"]
    score_color = "green" if score >= 80 else ("yellow" if score >= 60 else "red")

    console.print(
        f"\n[bold]Calidad del dataset:[/bold] "
        f"[{score_color}]{score}/100[/{score_color}]  |  "
        f"Filas duplicadas: [yellow]{calidad['filas_duplicadas']:,}[/yellow]  |  "
        f"Columnas 100% nulas: [red]{len(calidad['columnas_100pct_nulos'])}[/red]"
    )
