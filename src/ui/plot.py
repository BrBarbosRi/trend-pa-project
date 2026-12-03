# src/ui/plot.py
# Candles P&B (modo Brooks) + EMA + fundos coloridos por Always-In + marcadores de Breakout

from __future__ import annotations
import plotly.graph_objects as go
import pandas as pd
from typing import List, Tuple

def _segments_by_state(states: pd.Series, times: pd.Series) -> List[Tuple[pd.Timestamp, pd.Timestamp, int]]:
    """
    Divide a série 'states' (ex.: df['AlwaysIn']) em segmentos contínuos,
    retornando [(t_início, t_fim, estado), ...], onde tempos vêm de 'times' (ex.: df['Datetime']).
    """
    segs: List[Tuple[pd.Timestamp, pd.Timestamp, int]] = []
    if states is None or states.empty or times is None or times.empty:
        return segs

    # Garante alinhamento
    s = states.reset_index(drop=True)
    t = times.reset_index(drop=True)

    cur_state = int(s.iloc[0])
    start_i = 0
    for i in range(1, len(s)):
        val = int(s.iloc[i])
        if val != cur_state:
            segs.append((pd.to_datetime(t.iloc[start_i]), pd.to_datetime(t.iloc[i-1]), cur_state))
            cur_state = val
            start_i = i
    segs.append((pd.to_datetime(t.iloc[start_i]), pd.to_datetime(t.iloc[len(s)-1]), cur_state))
    return segs

def plot_price_with_ema(df: pd.DataFrame, title: str = ""):
    fig = go.Figure()

    # ====== Fundo por Always-In (antes dos candles, para ficar por baixo) ======
    if "AlwaysIn" in df.columns and "Datetime" in df.columns:
        y0 = float(df["Low"].min())
        y1 = float(df["High"].max())
        segs = _segments_by_state(df["AlwaysIn"], df["Datetime"])
        for (x0, x1, st) in segs:
            if st == 1:
                color = "rgba(0,160,0,0.08)"      # verde suave
            elif st == -1:
                color = "rgba(200,0,0,0.08)"      # vermelho suave
            else:
                color = "rgba(120,120,120,0.06)"  # cinza suave
            fig.add_shape(
                type="rect",
                xref="x", yref="y",
                x0=x0, x1=x1,
                y0=y0, y1=y1,
                fillcolor=color,
                line=dict(width=0),
                layer="below"
            )

    # ====== Candles P&B estilo Brooks ======
    fig.add_trace(go.Candlestick(
        x=df["Datetime"],
        open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
        name="OHLC",
        increasing_fillcolor="white",
        increasing_line_color="black",
        decreasing_fillcolor="black",
        decreasing_line_color="black"
    ))

    # ====== EMA ======
    if "EMA" in df.columns:
        fig.add_trace(go.Scatter(
            x=df["Datetime"], y=df["EMA"], mode="lines", name="EMA20"
        ))

    # ====== Marcadores de Breakout (opcionais) ======
    if "BO_Up" in df.columns and df["BO_Up"].any():
        bo_up = df[df["BO_Up"]]
        fig.add_trace(go.Scatter(
            x=bo_up["Datetime"], y=bo_up["High"],
            mode="markers", name="BO Up",
            marker=dict(symbol="triangle-up", size=9)
        ))
    if "BO_Down" in df.columns and df["BO_Down"].any():
        bo_dn = df[df["BO_Down"]]
        fig.add_trace(go.Scatter(
            x=bo_dn["Datetime"], y=bo_dn["Low"],
            mode="markers", name="BO Down",
            marker=dict(symbol="triangle-down", size=9)
        ))

    fig.update_layout(
        title=title,
        xaxis_rangeslider_visible=False,
        template="plotly_white",
        height=720,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0)
    )
    return fig
