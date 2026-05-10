"""
cleaner.py
----------
Auto-detects column types in scraped DataFrames and applies appropriate cleaning.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd


def limpiar_numeros(serie: pd.Series) -> pd.Series:
    return (
        serie.astype(str)
        .str.replace(r"[$€£¥\s]", "", regex=True)
        .str.replace(r"\.(?=\d{3}(?:[,\.]|$))", "", regex=True)
        .str.replace(",", ".", regex=False)
        .pipe(pd.to_numeric, errors="coerce")
    )


def limpiar_fechas(serie: pd.Series, fmt: str | None = None) -> pd.Series:
    if fmt:
        return pd.to_datetime(serie, format=fmt, errors="coerce")
    return pd.to_datetime(serie, errors="coerce", dayfirst=True)


def limpiar_texto(serie: pd.Series) -> pd.Series:
    return (
        serie.astype(str)
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .replace({"nan": pd.NA, "None": pd.NA, "": pd.NA})
    )


_DATE_PATTERN = re.compile(r"\d{2,4}[-/T]\d{1,2}[-/T]\d{1,4}")


def _looks_numeric(sample: pd.Series) -> bool:
    return limpiar_numeros(sample).notna().mean() >= 0.75


def _looks_date(sample: pd.Series) -> bool:
    str_sample = sample.astype(str)
    if str_sample.str.contains(_DATE_PATTERN, na=False).mean() < 0.5:
        return False
    return limpiar_fechas(sample).notna().mean() >= 0.5


def inferir_y_limpiar(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    for col in result.columns:
        serie = result[col]
        sample = serie.dropna().head(50)
        if sample.empty or pd.api.types.is_numeric_dtype(serie):
            continue
        if _looks_numeric(sample):
            result[col] = limpiar_numeros(serie)
        elif _looks_date(sample):
            result[col] = limpiar_fechas(serie)
        else:
            result[col] = limpiar_texto(serie)
    return result
