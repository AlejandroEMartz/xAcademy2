"""
loader.py
---------
Smart CSV loader with auto-detection of encoding, separator, and column types.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Optional

import chardet
import pandas as pd
from rich.console import Console
from rich.table import Table

console = Console()

SEPARATORS = [",", ";", "|", "\t"]


def cargar_csv(
    ruta: str | Path,
    sep: Optional[str] = None,
    encoding: Optional[str] = None,
) -> pd.DataFrame:
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"Archivo no encontrado: {ruta}")

    raw_bytes = ruta.read_bytes()

    if encoding is None:
        result = chardet.detect(raw_bytes)
        encoding = result.get("encoding") or "utf-8"
        confidence = result.get("confidence", 0)
        console.print(
            f"[dim]Encoding detectado:[/dim] [bold]{encoding}[/bold] "
            f"(confianza: {confidence:.0%})"
        )

    if sep is None:
        try:
            text_sample = raw_bytes[:4096].decode(encoding, errors="replace")
        except (LookupError, UnicodeDecodeError):
            text_sample = raw_bytes[:4096].decode("utf-8", errors="replace")

        first_line = text_sample.split("\n")[0] if "\n" in text_sample else text_sample
        sep = _detectar_separador(first_line)
        console.print(f"[dim]Separador detectado:[/dim] [bold]{repr(sep)}[/bold]")

    try:
        df = pd.read_csv(
            io.BytesIO(raw_bytes),
            sep=sep,
            encoding=encoding,
            encoding_errors="replace",
            low_memory=False,
        )
    except (UnicodeDecodeError, LookupError):
        console.print(
            "[yellow]Advertencia:[/yellow] fallo con encoding detectado, reintentando con utf-8."
        )
        df = pd.read_csv(
            io.BytesIO(raw_bytes),
            sep=sep,
            encoding="utf-8",
            encoding_errors="replace",
            low_memory=False,
        )

    console.print(
        f"[green]CSV cargado:[/green] {df.shape[0]:,} filas × {df.shape[1]} columnas"
    )
    return df


def clasificar_columnas(df: pd.DataFrame) -> dict[str, list[str]]:
    numericas: list[str] = []
    categoricas: list[str] = []
    fechas: list[str] = []

    for col in df.columns:
        dtype = df[col].dtype

        if pd.api.types.is_numeric_dtype(dtype):
            numericas.append(col)
        elif pd.api.types.is_datetime64_any_dtype(dtype):
            fechas.append(col)
        elif pd.api.types.is_string_dtype(dtype) or dtype == object:
            if _intentar_fecha(df[col]):
                df[col] = pd.to_datetime(df[col].astype(str), errors="coerce")
                fechas.append(col)
            else:
                categoricas.append(col)
        else:
            categoricas.append(col)

    return {"numericas": numericas, "categoricas": categoricas, "fechas": fechas}


def resumen_carga(df: pd.DataFrame, tipos: dict[str, list[str]]) -> None:
    table = Table(
        title="[bold cyan]Resumen de Carga del CSV[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Columna", style="cyan", no_wrap=True)
    table.add_column("Tipo detectado", justify="center")
    table.add_column("Dtype pandas", justify="center")
    table.add_column("No nulos", justify="right")
    table.add_column("% nulos", justify="right")
    table.add_column("Únicos", justify="right")
    table.add_column("Ejemplo", overflow="fold")

    col_tipo = {}
    for tipo_label, cols in tipos.items():
        for c in cols:
            col_tipo[c] = tipo_label

    for col in df.columns:
        serie = df[col]
        tipo = col_tipo.get(col, "desconocido")
        dtype_str = str(serie.dtype)
        n_nulos = int(serie.isna().sum())
        pct_nulos = f"{n_nulos / len(df) * 100:.1f}%"
        n_unicos = int(serie.nunique(dropna=True))
        ejemplo = str(serie.dropna().iloc[0]) if serie.notna().any() else "N/A"
        if len(ejemplo) > 30:
            ejemplo = ejemplo[:27] + "..."

        color_tipo = {
            "numericas": "green",
            "categoricas": "yellow",
            "fechas": "blue",
        }.get(tipo, "white")

        table.add_row(
            col,
            f"[{color_tipo}]{tipo}[/{color_tipo}]",
            dtype_str,
            str(len(df) - n_nulos),
            pct_nulos,
            str(n_unicos),
            ejemplo,
        )

    console.print(table)


def _detectar_separador(line: str) -> str:
    best_sep = ","
    best_count = 0
    for s in SEPARATORS:
        count = len(line.split(s))
        if count > best_count:
            best_count = count
            best_sep = s
    return best_sep


def _intentar_fecha(serie: pd.Series, umbral: float = 0.5) -> bool:
    muestra = serie.dropna()
    if muestra.empty:
        return False
    primer = str(muestra.iloc[0])
    date_hints = ["-", "/", "T", "Z"]
    if not any(h in primer for h in date_hints):
        return False
    try:
        convertidos = pd.to_datetime(muestra, errors="coerce")
        fraccion = convertidos.notna().mean()
        return fraccion >= umbral
    except Exception:
        return False
