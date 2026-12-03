# test_fetch.py
from src.adapters.yfinance_adapter import download_ohlc, save_csv
import os

symbol = "BOVA11.SA"   # pode trocar para "BTC-USD" se preferir
interval = "5m"        # alvo do Brooks
period = "30d"         # janela intraday suportada pelo yfinance

df = download_ohlc(symbol, interval=interval, period=period)
print(df.head())
print(df.tail())
print("Linhas:", len(df))

out_path = os.path.join("data", "raw", f"{symbol.replace(':','_')}_{interval}.csv")
save_csv(df, out_path)
print("Salvo em:", out_path)
