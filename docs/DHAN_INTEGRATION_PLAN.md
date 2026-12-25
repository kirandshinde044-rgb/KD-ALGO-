# KD ALGO — DhanHQ integration plan

## Current implementation
- The Android app remains DEMO until live data is configured and verified.
- A server-side, read-only Dhan adapter now calls Dhan's market-feed LTP endpoint and option-chain endpoint.
- The index route expects NIFTY 50, BANK NIFTY and SENSEX security IDs and exchange segments to be set in Render environment variables.
- The ATM CE/PE premiums are derived from Dhan's option-chain response.
- Read-only intraday OHLCV candles are implemented through Dhan `POST /charts/intraday`; 1/5/15/25/60-minute intervals are supported.\n- Experimental 5-minute trend analysis is implemented from completed candles only: EMA 9/21, RSI 14 and ADX 14. Labels are informational and are not validated trading signals.
- No trading/order-placement route exists.

## Security
Dhan credentials must stay in Render server-side environment variables. Never put credentials in the APK, GitHub source, screenshots, or chat. Do not ask the user to share passwords, PINs, TOTP codes, API secrets, or access tokens in chat.

## Required setup gates
1. Confirm the Dhan Data API subscription is active.
2. Generate a current Dhan access token and set it with the client ID in Render Environment.
3. Verify NIFTY 50, BANK NIFTY and SENSEX security IDs and exchange segments against Dhan's current security master; do not guess or rely on stale hardcoded IDs.
4. Keep `APP_ENV=demo` until the credentials, instrument IDs and first live quote response are verified.
5. Test market quotes, option-chain expiry, ATM strike, missing data, market holidays, token expiry and Dhan rate limits.
6. Only after successful verification set `APP_ENV=live`, redeploy, and confirm live values in the Android app.\n7. Run mocked adapter tests in CI and then validate candle timestamps/values against an authenticated Dhan Data API response before relying on the trend labels.

## API behavior
- `GET /v1/status`
- `GET /v1/market/indices`
- `GET /v1/options/chain?underlying=NIFTY&expiry=YYYY-MM-DD`
- `GET /v1/history/candles?security_id=13&interval=5m`\n- `GET /v1/analysis/trend?underlying=NIFTY`
- All endpoints are read-only.

## KD Trend v1 (experimental)
Calculate only from completed 5-minute candles:
- EMA 9 and EMA 21
- RSI 14
- ADX 14

The label (STRONG BUY / BUY / SIDEWAYS / SELL / STRONG SELL) is experimental, not a validated trading strategy or investment recommendation. Backtest and paper-test before relying on it.

## Data subscription
Dhan's current support page lists Data API at ₹499 + applicable GST per month. Confirm current pricing and entitlement in Dhan before subscribing. The user previously had a Dhan account but had not subscribed to the Data API.
