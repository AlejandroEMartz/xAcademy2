"""
exporter.py
-----------
Power BI export module: Excel multi-sheet, clean CSV, and plain text report.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from rich.console import Console

console = Console()


def exportar_excel_multisheet(
    df: pd.DataFrame,
    stats_df: pd.DataFrame,
    perfil_df: pd.DataFrame,
    outliers_df: pd.DataFrame,
    correlaciones: tuple[pd.DataFrame, pd.DataFrame],
    ruta_salida: str | Path,
) -> None:
    ruta_salida = Path(ruta_salida)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    pearson_df, spearman_df = correlaciones

    sheets: dict[str, pd.DataFrame] = {
        "Datos_Limpios": df,
        "Estadisticas": _reset_index_safe(stats_df),
        "Perfil": _reset_index_safe(perfil_df),
        "Outliers": outliers_df if not outliers_df.empty else pd.DataFrame({"info": ["Sin datos"]}),
        "Correlacion_Pearson": _reset_index_safe(pearson_df),
        "Correlacion_Spearman": _reset_index_safe(spearman_df),
    }

    with pd.ExcelWriter(ruta_salida, engine="openpyxl") as writer:
        for sheet_name, sheet_df in sheets.items():
            export_df = _prepare_for_excel(sheet_df)
            export_df.to_excel(writer, sheet_name=sheet_name, index=False)
            _format_sheet(writer.sheets[sheet_name], sheet_name)

    console.print(f"[green]Excel exportado:[/green] {ruta_salida}")


def exportar_csv_limpio(df: pd.DataFrame, ruta_salida: str | Path) -> None:
    ruta_salida = Path(ruta_salida)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    _prepare_for_excel(df).to_csv(ruta_salida, index=False, encoding="utf-8-sig")
    console.print(f"[green]CSV limpio exportado:[/green] {ruta_salida}")


def generar_reporte_txt(
    df: pd.DataFrame,
    calidad: dict[str, Any],
    stats: pd.DataFrame,
    ruta_salida: str | Path,
) -> None:
    ruta_salida = Path(ruta_salida)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    sep = "=" * 70

    lines += [sep, "  REPORTE DE ANÁLISIS DE DATOS", f"  Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", sep, ""]

    lines += ["CALIDAD DEL DATASET", "-" * 40,
              f"  Total filas:             {calidad['total_filas']:>10,}",
              f"  Total columnas:          {calidad['total_columnas']:>10,}",
              f"  Filas duplicadas:        {calidad['filas_duplicadas']:>10,}  ({calidad['pct_duplicadas']:.1f}%)",
              f"  Columnas 100% nulas:     {len(calidad.get('columnas_100pct_nulos', [])):>10,}",
              f"  Score de calidad:        {calidad['score_calidad']:>10.1f} / 100", ""]

    if not stats.empty:
        lines += ["ESTADÍSTICAS DESCRIPTIVAS (columnas numéricas)", "-" * 40]
        for col_name, row in stats.iterrows():
            lines.append(f"\n  [{col_name}]")
            for metric in ["count", "mean", "std", "min", "50%", "max", "skewness", "kurtosis", "cv", "iqr", "outliers_iqr"]:
                if metric in row.index and pd.notna(row[metric]):
                    val = row[metric]
                    if metric in ("count", "outliers_iqr"):
                        lines.append(f"    {metric:<20} {int(val):>12,}")
                    else:
                        lines.append(f"    {metric:<20} {float(val):>12.4f}")
        lines.append("")

    lines += ["COLUMNAS DEL DATASET", "-" * 40]
    for col in df.columns:
        dtype = str(df[col].dtype)
        n_nulos = int(df[col].isna().sum())
        pct = n_nulos / len(df) * 100 if len(df) > 0 else 0
        lines.append(f"  {col:<30} {dtype:<15} nulos: {n_nulos:>5} ({pct:.1f}%)")

    lines += ["", sep, "  FIN DEL REPORTE", sep]
    ruta_salida.write_text("\n".join(lines), encoding="utf-8")
    console.print(f"[green]Reporte TXT exportado:[/green] {ruta_salida}")


def _reset_index_safe(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or isinstance(df.index, pd.RangeIndex):
        return df
    return df.reset_index()


def _prepare_for_excel(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    for col in result.columns:
        if pd.api.types.is_datetime64_any_dtype(result[col]):
            try:
                if result[col].dt.tz is not None:
                    result[col] = result[col].dt.tz_localize(None)
            except Exception:
                result[col] = result[col].astype(str)
    return result


def _format_sheet(ws, sheet_name: str) -> None:
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for col_idx, col_cells in enumerate(ws.columns, start=1):
        max_len = max((len(str(cell.value)) for cell in col_cells if cell.value is not None), default=0)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 2, 40)

    ws.freeze_panes = "A2"

    light_fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
    for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
        if row_idx % 2 == 0:
            for cell in row:
                if cell.fill.fill_type == "none" or cell.fill.start_color.rgb == "00000000":
                    cell.fill = light_fill
