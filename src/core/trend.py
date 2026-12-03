# src/core/trend.py
# Cálculo do Always-In e marcação de breakouts (versão MVP, fiel à leitura de Price Action)

from __future__ import annotations
import pandas as pd

def _is_strong_bull_bar(row, body_mult=1.2, wick_ratio_max=0.5) -> bool:
    """Barra 'bull' forte: corpo acima da mediana recente e pouca sombra superior."""
    body_ok = row["Body"] >= body_mult * (row["BodyMedian20"] if pd.notna(row["BodyMedian20"]) else row["Body"])
    # Se for bull (Close >= Open), queremos pouca sombra superior:
    if row["Close"] >= row["Open"]:
        wick_ok = (row["UpperWick"] <= wick_ratio_max * max(row["Body"], 1e-12))
        return body_ok and wick_ok
    return False

def _is_strong_bear_bar(row, body_mult=1.2, wick_ratio_max=0.5) -> bool:
    """Barra 'bear' forte: corpo acima da mediana recente e pouca sombra inferior."""
    body_ok = row["Body"] >= body_mult * (row["BodyMedian20"] if pd.notna(row["BodyMedian20"]) else row["Body"])
    # Se for bear (Close < Open), queremos pouca sombra inferior:
    if row["Close"] < row["Open"]:
        wick_ok = (row["LowerWick"] <= wick_ratio_max * max(row["Body"], 1e-12))
        return body_ok and wick_ok
    return False

def compute_always_in(df: pd.DataFrame, body_mult: float = 1.2, wick_ratio_max: float = 0.5, overlap_neutral: float = 3.0) -> pd.DataFrame:
    """
    Marca o estado Always-In do mercado:
      - 1 = bull, -1 = bear, 0 = neutro/range
    Heurística fiel ao espírito do Brooks (MVP):
      - Breakouts fortes acima/abaixo da EMA alternam o estado.
      - Sobreposição muito alta força neutro.
    """
    out = df.copy()
    states = []
    current_state = 0  # começa neutro

    for i in range(len(out)):
        row = out.iloc[i]

        bull_break = (row["Close"] > row["EMA"]) and _is_strong_bull_bar(row, body_mult, wick_ratio_max)
        bear_break = (row["Close"] < row["EMA"]) and _is_strong_bear_bar(row, body_mult, wick_ratio_max)

        if bull_break and not bear_break:
            current_state = 1
        elif bear_break and not bull_break:
            current_state = -1
        else:
            # se o mercado está com muita sobreposição, ficar neutro
            if row["Overlap5"] > overlap_neutral:
                current_state = 0
            # caso contrário, mantemos o estado anterior

        states.append(current_state)

    out["AlwaysIn"] = states
    return out

def mark_breakouts(df: pd.DataFrame, body_mult: float = 1.2, wick_ratio_max: float = 0.5) -> pd.DataFrame:
    """
    Cria flags booleanas para 'breakouts' fortes (MVP):
      - BO_Up: Close > EMA e barra bull forte (pouca sombra superior)
      - BO_Down: Close < EMA e barra bear forte (pouca sombra inferior)
    """
    out = df.copy()
    out["BO_Up"] = out.apply(lambda r: (r["Close"] > r["EMA"]) and _is_strong_bull_bar(r, body_mult, wick_ratio_max), axis=1)
    out["BO_Down"] = out.apply(lambda r: (r["Close"] < r["EMA"]) and _is_strong_bear_bar(r, body_mult, wick_ratio_max), axis=1)
    return out
