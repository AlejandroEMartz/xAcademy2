"""
analytics.py
------------
Advanced analytics: outlier detection, trend analysis, clustering, PCA.
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


def detectar_outliers(df: pd.DataFrame, numericas: list[str]) -> pd.DataFrame:
    result = df.copy()
    outlier_cols: list[str] = []

    for col in numericas:
        serie = df[col]
        q1 = serie.quantile(0.25)
        q3 = serie.quantile(0.75)
        iqr = q3 - q1
        lb = q1 - 1.5 * iqr
        ub = q3 + 1.5 * iqr
        iqr_col = f"{col}_outlier_iqr"
        result[iqr_col] = (serie < lb) | (serie > ub)
        outlier_cols.append(iqr_col)

        mean = serie.mean()
        std = serie.std()
        zscore_col = f"{col}_outlier_zscore"
        if std > 0:
            result[zscore_col] = ((serie - mean) / std).abs() > 3
        else:
            result[zscore_col] = False
        outlier_cols.append(zscore_col)

    result["es_outlier_alguno"] = result[outlier_cols].any(axis=1) if outlier_cols else False
    return result


def resumen_outliers(df: pd.DataFrame, numericas: list[str]) -> pd.DataFrame:
    registros = []

    for col in numericas:
        serie = df[col].dropna()
        n_valid = len(serie)

        q1 = serie.quantile(0.25)
        q3 = serie.quantile(0.75)
        iqr = q3 - q1
        lb = q1 - 1.5 * iqr
        ub = q3 + 1.5 * iqr
        n_iqr = int(((serie < lb) | (serie > ub)).sum())
        pct_iqr = round(n_iqr / n_valid * 100, 2) if n_valid > 0 else 0.0

        mean = serie.mean()
        std = serie.std()
        n_z = int(((serie - mean) / std).abs().gt(3).sum()) if std > 0 else 0
        pct_z = round(n_z / n_valid * 100, 2) if n_valid > 0 else 0.0

        registros.append({"columna": col, "n_outliers_iqr": n_iqr, "pct_outliers_iqr": pct_iqr, "n_outliers_zscore": n_z, "pct_outliers_zscore": pct_z})

    return pd.DataFrame(registros)


def analisis_tendencia(df: pd.DataFrame, col_fecha: str, col_valor: str) -> pd.DataFrame:
    if col_fecha not in df.columns or col_valor not in df.columns:
        return pd.DataFrame()

    ts = df[[col_fecha, col_valor]].copy()
    ts[col_fecha] = pd.to_datetime(ts[col_fecha], errors="coerce")
    ts = ts.dropna(subset=[col_fecha, col_valor]).set_index(col_fecha).sort_index()

    monthly = ts[col_valor].resample("ME").mean().reset_index()
    monthly.columns = ["fecha", "valor_medio"]
    monthly["rolling_mean_3m"] = monthly["valor_medio"].rolling(window=3, center=True, min_periods=1).mean().round(4)

    n = len(monthly)
    tendencia = "estable"
    if n >= 2:
        x = np.arange(n)
        y = monthly["valor_medio"].values
        mask = ~np.isnan(y)
        if mask.sum() >= 2:
            slope, *_ = np.polyfit(x[mask], y[mask], 1)
            mean_y = np.nanmean(y)
            if slope > 0.01 * mean_y:
                tendencia = "alza"
            elif slope < -0.01 * mean_y:
                tendencia = "baja"

    monthly["tendencia"] = tendencia
    return monthly


def clustering_kmeans(df: pd.DataFrame, numericas: list[str], n_clusters: int = 3) -> pd.Series:
    if not numericas:
        return pd.Series([-1] * len(df), index=df.index, name="cluster")

    subset = df[numericas]
    mask_valid = subset.notna().all(axis=1)
    labels = pd.Series(-1, index=df.index, name="cluster", dtype=int)

    if mask_valid.sum() < n_clusters:
        return labels

    X = subset.loc[mask_valid].values
    X_scaled = StandardScaler().fit_transform(X)
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
    km.fit(X_scaled)
    labels.loc[mask_valid] = km.labels_
    return labels


def reduccion_pca(df: pd.DataFrame, numericas: list[str], n_components: int = 2) -> tuple[pd.DataFrame, np.ndarray]:
    if not numericas:
        return pd.DataFrame(), np.array([])

    subset = df[numericas].dropna()
    if len(subset) < n_components:
        return pd.DataFrame(), np.array([])

    actual_components = min(n_components, len(numericas), len(subset))
    X_scaled = StandardScaler().fit_transform(subset.values)
    pca = PCA(n_components=actual_components, random_state=42)
    components = pca.fit_transform(X_scaled)

    col_names = [f"PC{i+1}" for i in range(actual_components)]
    pca_df = pd.DataFrame(components, index=subset.index, columns=col_names)
    return pca_df, pca.explained_variance_ratio_
