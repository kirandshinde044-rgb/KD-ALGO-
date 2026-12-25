# KD ALGO XM MT5 read-only feed setup

This integration is read-only. The EA sends XAUUSD and XAUEUR bid/ask plus the last 100 completed M5 candles. It contains no trade/order functions.

## 1. Configure the backend secret on Render
1. Open the KD ALGO web service in Render.
2. Open Environment.
3. Add an environment variable named `KD_XM_INGEST_TOKEN`.
4. Set its value to a long random secret (at least 32 characters). Do not commit this value to GitHub or share it in public.
5. Save changes and wait for the service to redeploy.

The backend stores the latest feed in process memory. If Render restarts/redeploys, the feed is empty until the MT5 EA sends again.

## 2. Install the sender in XM MT5
1. Download `mt5/KD_ALGO_XM_Data_Sender.mq5` from this repository.
2. In MT5, use File > Open Data Folder, then open `MQL5/Experts`.
3. Copy the MQ5 file there and open it in MetaEditor.
4. In the EA inputs, set `InpSecretToken` to exactly the Render `KD_XM_INGEST_TOKEN` value.
5. Confirm the exact symbol names in Market Watch. If the broker uses a suffix, change `InpGoldSymbol` / `InpEuroGoldSymbol` to those exact names.
6. In MT5, open Tools > Options > Expert Advisors and enable WebRequest for:
   `https://kd-algo-api-uya5.onrender.com`
7. Compile the EA, attach it to any chart, and enable Algo Trading. The EA itself only transmits market data; it does not trade.

## 3. Check the app
Keep MT5 running and connected to XM. Wait for at least 30 completed M5 candles to be available. KD ALGO polls the XM feed every 15 seconds and displays:
- XAUUSD and XAUEUR bid/ask midpoint price
- M5 EMA 9/21, RSI 14 and ADX 14
- recent 20-candle support/resistance
- BUY, SELL or WAIT suggestion

If data is missing, older than 180 seconds, or indicators are not ready, the app must show WAIT. This is an experimental indicator-based suggestion, not a guarantee or a validated trading strategy.

## Troubleshooting
- HTTP 401 in MT5 Experts log: the EA token and Render environment token do not match, or Render has not redeployed.
- WebRequest error: add the Render host to MT5's allowed WebRequest URLs.
- No symbol data: verify the exact broker symbol names and load M5 history in MT5.
- WAIT / INSUFFICIENT_DATA: wait for 30+ completed M5 candles.
- Render restart: keep the EA running; it will repopulate the in-memory feed.
