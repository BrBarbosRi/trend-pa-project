# src/adapters/yfinance_adapter.py
# Baixa OHLCV via yfinance e normaliza para: Datetime, Open, High, Low, Close, Volume

from __future__ import annotations
import pandas as pd
import yfinance as yf

_VALID_INTERVALS = {
    "1m","2m","5m","15m","30m","60m","90m","1h","1d","5d","1wk","1mo","3mo"
}
_DEFAULT_PERIOD_FOR_INTERVAL = {
    "1m": "5d",
    "2m": "30d",
    "5m": "30d",
    "15m": "60d",
    "30m": "60d",
    "60m": "1y", "90m": "1y", "1h": "1y",
}

def _normalize_interval(interval: str) -> str:
    iv = interval.lower().strip()
    return "60m" if iv == "1h" else iv

def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Achata MultiIndex (se houver) e transforma tudo em minúsculas sem espaços extras."""
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [" ".join([str(c) for c in tup if str(c) != ""]).strip()
                      for tup in df.columns.values]
    df = df.rename(columns={c: str(c).strip().lower() for c in df.columns})
    return df

def _strip_symbol_suffix(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Remove sufixos do símbolo das colunas (ex.: 'open bova11.sa' -> 'open')."""
    sym = symbol.lower().strip()
    # Alguns retornos vêm como 'open bova11.sa', 'adj close bova11.sa', etc.
    newcols = []
    for c in df.columns:
        if c.endswith(" " + sym):
            c = c[:-(len(sym)+1)]  # remove ' ' + sym
        newcols.append(c)
    df.columns = newcols
    return df

def _map_to_standard_names(df: pd.DataFrame) -> pd.DataFrame:
    """
    Mapeia nomes possíveis -> nomes padrão.
    - 'adj close' (se existir) vira 'close' (a prioridade é close, mas adj close serve de fallback).
    """
    colmap = {}
    cols = set(df.columns)
    # prioridade: 'close'; se não houver, usa 'adj close'
    if "close" not in cols and "adj close" in cols:
        df = df.rename(columns={"adj close": "close"})

    mapping = {
        "date": "datetime",
        "datetime": "datetime",
        "open": "open",
        "high": "high",
        "low": "low",
        "close": "close",
        "volume": "volume",
    }
    for c in list(df.columns):
        if c in mapping:
            colmap[c] = mapping[c]
        else:
            colmap[c] = c
    df = df.rename(columns=colmap)
    return df

def download_ohlc(symbol: str, interval: str = "5m", period: str | None = None) -> pd.DataFrame:
    interval = _normalize_interval(interval)
    if interval not in _VALID_INTERVALS:
        raise ValueError(f"Interval inválido: {interval}. Válidos: {_VALID_INTERVALS}")
    if period is None and interval in _DEFAULT_PERIOD_FOR_INTERVAL:
        period = _DEFAULT_PERIOD_FOR_INTERVAL[interval]
    if period is None:
        period = "30d"

    df = yf.download(
        tickers=symbol,
        interval=interval,
        period=period,
        progress=False,
        auto_adjust=False,
        prepost=False,
        threads=True,
        group_by="column",  # evita alguns multiindex
    )
    if df is None or df.empty:
        raise RuntimeError(f"Nenhum dado retornado para {symbol} em interval={interval}, period={period}")

    df = df.reset_index()
    df = _flatten_columns(df)
    df = _strip_symbol_suffix(df, symbol)   # <-- remove ' ... bova11.sa'
    df = _map_to_standard_names(df)

    # Normaliza 'Datetime'
    if "datetime" not in df.columns:
        # usa a primeira coluna como temporal, se necessário
        first_col = df.columns[0]
        df = df.rename(columns={first_col: "datetime"})
    df["datetime"] = pd.to_datetime(df["datetime"], utc=True, errors="coerce").dt.tz_convert(None)

    needed = ["datetime", "open", "high", "low", "close", "volume"]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise RuntimeError(f"Colunas ausentes após normalização: {missing}. Colunas atuais: {list(df.columns)}")

    df = df[needed].sort_values("datetime").reset_index(drop=True)
    # Renomeia para Title Case final
    df = df.rename(columns={c: c.capitalize() for c in ["datetime","open","high","low","close","volume"]})
    return df

def save_csv(df: pd.DataFrame, path: str) -> None:
    df.to_csv(path, index=False, encoding="utf-8")
