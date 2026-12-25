# KD ALGO backend

Read-only FastAPI backend with a server-side DhanHQ Data API adapter.

## Current behavior
- `GET /v1/status` reports DEMO unless the server-side Dhan settings and all three index security IDs are configured.
- `GET /v1/market/indices` requests NIFTY 50, BANK NIFTY and SENSEX LTP from Dhan's `/marketfeed/ltp` endpoint.
- `GET /v1/options/chain?underlying=NIFTY&expiry=YYYY-MM-DD` requests an option chain and derives the ATM CE/PE premium.\n- `GET /v1/analysis/options-direction?underlying=NIFTY&expiry=YYYY-MM-DD` provides a conservative CE WATCH / PE WATCH / WAIT bias using PCR, near-ATM OI and ATM premiums. It is snapshot-based and does not confirm OI buildup/unwinding or price trend.
- `GET /v1/history/candles?security_id=13&interval=5m` returns normalized intraday OHLCV candles from Dhan. Optional parameters: `exchange_segment` (default `IDX_I`), `instrument` (default `INDEX`), `from_date`, and `to_date` (YYYY-MM-DD). Requests are limited to 31 calendar days.\n- `GET /v1/analysis/trend?underlying=NIFTY` calculates an experimental trend from completed 5-minute candles using EMA 9/21, RSI 14 and ADX 14. It never creates trade orders.
- No order-placement endpoints are included.

## Server setup
Set these in Render -> kd-algo-api -> Environment. Do not put credentials in GitHub, Android, screenshots or chat.

- `APP_ENV=demo` (keep this until Data API calls have been verified)
- `DHAN_CLIENT_ID`
- `DHAN_ACCESS_TOKEN`
- `DHAN_NIFTY_SECURITY_ID`
- `DHAN_BANKNIFTY_SECURITY_ID`
- `DHAN_SENSEX_SECURITY_ID`
- `DHAN_NIFTY_SEGMENT`, `DHAN_BANKNIFTY_SEGMENT`, `DHAN_SENSEX_SEGMENT` (default `IDX_I`; verify against Dhan's current security master)

The three security IDs and exchange segments must be checked against Dhan's current instrument master before setting `APP_ENV=live`. A configured status is not proof that the Data API subscription is active; a successful live quote request is required.

## Local run
1. Python 3.10+
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set local test values.
4. `uvicorn main:app --reload`
5. Open `/docs`.

## Dhan references
- API docs: https://docs.dhanhq.co/cloud\n- Historical intraday endpoint: `POST /charts/intraday`; supported intervals include 1, 5, 15, 25 and 60 minutes. See the official DhanHQ Python SDK implementation: https://github.com/dhan-oss/DhanHQ-py/blob/main/src/dhanhq/_historical_data.py
- Data API plans: https://dhan.co/support/platforms/dhanhq-api/what-are-the-available-api-subscription-plans-and-how-can-i-subscribe-to-them/

Dhan Data API subscription is required for live quotes and option-chain data. The adapter is read-only and never places orders.
