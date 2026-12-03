# main.py
# Pipeline principal do projeto Trend PA (Price Action)

import os
import webbrowser
import pandas as pd

from src.adapters.yfinance_adapter import download_ohlc, save_csv
from src.core.candles import add_candle_features
from src.core.trend import compute_always_in, mark_breakouts
from src.ui.plot import plot_price_with_ema

# ========================
# CONFIGURAÇÕES
# ========================
SYMBOL = "BOVA11.SA"    # ativo para backtest (pode trocar para "PETR4.SA", "BTC-USD", etc)
INTERVAL = "5m"         # timeframe alvo do Al Brooks
PERIOD = "30d"          # limite do yfinance para 5m
RAW_CSV = os.path.join("data", "raw", f"{SYMBOL}_{INTERVAL}.csv")
PROC_CSV = os.path.join("data", "processed", f"{SYMBOL}_{INTERVAL}_processed.csv")
HTML_OUT = os.path.join("reports", f"{SYMBOL}_{INTERVAL}_price_ema.html")


# ========================
# PIPELINE
# ========================
def main():
    # 1) Baixar OHLCV
    print("[INFO] Baixando dados...")
    df = download_ohlc(SYMBOL, interval=INTERVAL, period=PERIOD)
    save_csv(df, RAW_CSV)
    print(f"[OK] CSV salvo: {RAW_CSV}")

    # 2) Adicionar features de candles
    df_feat = add_candle_features(df, ema_len=20)

    # 3) Calcular Always-In e breakouts
    df_feat = compute_always_in(df_feat)
    df_feat = mark_breakouts(df_feat)
    save_csv(df_feat, PROC_CSV)
    print(f"[OK] CSV processado salvo: {PROC_CSV}")

    # 4) Plot candles + EMA + fundos Always-In + marcadores BO
    fig = plot_price_with_ema(df_feat, title=f"{SYMBOL} {INTERVAL} – Price + EMA20")
    fig.write_html(HTML_OUT)
    print(f"[OK] Gráfico HTML: {HTML_OUT}")

    # Abrir automaticamente no navegador
    webbrowser.open(HTML_OUT)


# ========================
# ENTRYPOINT
# ========================
if __name__ == "__main__":
    main()
