# src/core/candles.py
# Funções utilitárias para cálculo de EMA e features de candle

from __future__ import annotations
import pandas as pd
import numpy as np

def ema(series: pd.Series, length: int) -> pd.Series:
    """EMA clássica (Exponential Moving Average)."""
    return series.ewm(span=length, adjust=False).mean()

def add_candle_features(df: pd.DataFrame, ema_len: int = 20) -> pd.DataFrame:
    """
    Adiciona colunas úteis para leitura de Price Action
    """
    req = {"Open","High","Low","Close"}
    missing = req - set(df.columns)
    if missing:
        raise ValueError(f"Faltam colunas {missing} em df. Esperado {req}")

    out = df.copy()

    # 🔧 Garantir que os preços sejam numéricos
    for col in ["Open","High","Low","Close","Volume"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")

    out["Body"] = (out["Close"] - out["Open"]).abs()
    out["Range"] = (out["High"] - out["Low"]).clip(lower=0)

    # Sombras (considerando candles bull/bear)
    oc_max = out[["Open","Close"]].max(axis=1)
    oc_min = out[["Open","Close"]].min(axis=1)
    out["UpperWick"] = (out["High"] - oc_max).clip(lower=0)
    out["LowerWick"] = (oc_min - out["Low"]).clip(lower=0)

    # Mediana do corpo para 20 barras (comparador robusto)
    out["BodyMedian20"] = out["Body"].rolling(20, min_periods=1).median()

    # EMA (regra prática do Brooks)
    out["EMA"] = ema(out["Close"], ema_len)

    # Sobreposição: soma de ranges / (HighMax - LowMin) em janela curta (5)
    N = 5
    rng_sum = out["Range"].rolling(N, min_periods=1).sum()
    hi = out["High"].rolling(N, min_periods=1).max()
    lo = out["Low"].rolling(N, min_periods=1).min()
    span = (hi - lo).replace(0, np.nan)
    out["Overlap5"] = (rng_sum / span).fillna(np.inf)  # quanto maior, mais "apertado/ruidoso"

    return out
