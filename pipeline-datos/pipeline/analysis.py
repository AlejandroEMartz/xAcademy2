"""
analysis.py
-----------
Statistical and descriptive analysis module.
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats


def estadisticas_descriptivas(df: pd.DataFrame, numericas: list[str]) -> pd.DataFrame:
    if not numericas:
        return pd.DataFrame()

    subset = df[numericas]
    desc = subset.describe().T

    desc["skewness"] = subset.skew(numeric_only=True)
    desc["kurtosis"] = subset.kurtosis(numeric_only=True)
    desc["cv"] = desc["std"] / desc["mean"].abs()
    desc["cv"] = desc["cv"].replace([np.inf, -np.inf], np.nan)

    q75 = subset.quantile(0.75)
    q25 = subset.quantile(0.25)
    desc["iqr"] = q75 - q25

    outlier_counts = {}
    for col in numericas:
        q1 = q25[col]
        q3 = q75[col]
        iqr_val = q3 - q1
        lb = q1 - 1.5 * iqr_val
        ub = q3 + 1.5 * iqr_val
        serie = df[col].dropna()
        outlier_counts[col] = int(((serie < lb) | (serie > ub)).sum())

    desc["outliers_iqr"] = pd.Series(outlier_counts)

    numeric_cols_result = desc.select_dtypes(include="number").columns
    desc[numeric_cols_result] = desc[numeric_cols_result].round(4)

    return desc


def analisis_categoricas(df: pd.DataFrame, categoricas: list[str]) -> dict[str, dict]:
    resultado: dict[str, dict] = {}

    for col in categoricas:
        serie = df[col].dropna()
        vc = serie.value_counts()
        vc_pct = serie.value_counts(normalize=True) * 100

        mode_val = vc.index[0] if len(vc) > 0 else None
        cardinality = int(serie.nunique())

        probs = vc_pct.values / 100.0
        probs = probs[probs > 0]
        entropy_val = float(-np.sum(probs * np.log2(probs))) if len(probs) > 0 else 0.0

        resultado[col] = {
            "value_counts": vc,
            "value_pct": vc_pct.round(2),
            "mode": mode_val,
            "cardinality": cardinality,
            "entropy": round(entropy_val, 4),
        }

    return resultado


def test_normalidad(df: pd.DataFrame, numericas: list[str]) -> pd.DataFrame:
    registros = []
    for col in numericas:
        serie = df[col].dropna().astype(float)
        n = len(serie)
        if n < 3:
            registros.append({"col": col, "test_usado": "insuficiente", "estadistico": np.nan, "p_valor": np.nan, "es_normal": np.nan})
            continue

        if n < 5000:
            stat, pval = stats.shapiro(serie.iloc[:5000])
            test_name = "Shapiro-Wilk"
        else:
            z_scores = (serie - serie.mean()) / serie.std()
            stat, pval = stats.kstest(z_scores, "norm")
            test_name = "Kolmogorov-Smirnov"

        registros.append({
            "col": col,
            "test_usado": test_name,
            "estadistico": round(float(stat), 6),
            "p_valor": round(float(pval), 6),
            "es_normal": bool(pval > 0.05),
        })

    return pd.DataFrame(registros)


def matriz_correlacion(df: pd.DataFrame, numericas: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not numericas or len(numericas) < 2:
        empty = pd.DataFrame()
        return empty, empty

    subset = df[numericas].dropna()
    pearson = subset.corr(method="pearson").round(4)
    spearman = subset.corr(method="spearman").round(4)
    return pearson, spearman


def analisis_bivariado(df: pd.DataFrame, numericas: list[str], target: Optional[str] = None) -> pd.DataFrame:
    if target is None or target not in numericas:
        return pd.DataFrame()

    features = [c for c in numericas if c != target]
    registros = []

    for feat in features:
        pair = df[[feat, target]].dropna()
        if len(pair) < 3:
            continue

        p_r, p_p = stats.pearsonr(pair[feat], pair[target])
        s_r, s_p = stats.spearmanr(pair[feat], pair[target])

        registros.append({
            "feature": feat,
            "pearson_r": round(float(p_r), 4),
            "pearson_p": round(float(p_p), 6),
            "spearman_r": round(float(s_r), 4),
            "spearman_p": round(float(s_p), 6),
            "abs_pearson": round(abs(float(p_r)), 4),
        })

    result = pd.DataFrame(registros)
    if not result.empty:
        result = result.sort_values("abs_pearson", ascending=False).reset_index(drop=True)
    return result
