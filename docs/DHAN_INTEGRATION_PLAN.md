# KD ALGO — DhanHQ integration plan

## Current status
The Android app is a demo-only dashboard. No Dhan credentials, live prices, option-chain values, or trading actions are present.

## Integration architecture
Use a small server-side adapter between the Android app and DhanHQ. Do not put Dhan client secrets, access tokens, or refresh credentials in the APK, source control, screenshots, or chat messages.

Android app -> KD ALGO backend -> DhanHQ Data API / market feed

The backend must:
- Store Dhan credentials in server-side environment secrets or a secrets manager.
- Authenticate to DhanHQ and handle token expiry/renewal according to Dhan's current documented process.
- Expose only read-only endpoints to the Android app for the first release.
- Validate instrument identifiers and market sessions.
- Cache quotes/option-chain responses and respect Dhan rate limits and subscription entitlements.
- Return timestamps, source, and data status with every response.
- Never present stale, delayed, demo, or missing values as live data.

## Suggested read-only app endpoints
- GET /v1/market/indices
- GET /v1/options/chain?underlying=NIFTY&expiry=...
- GET /v1/history/candles?securityId=...&interval=5m&from=...&to=...
- GET /v1/status

Each successful response should include:
- provider: "DHAN"
- mode: "LIVE" or "DELAYED" or "DEMO"
- exchange timestamp and server received timestamp
- instrument/expiry identifiers
- data freshness indicator

## KD Trend v1 (experimental)
Calculate only from completed 5-minute candles:
- EMA 9 and EMA 21
- RSI 14
- ADX 14

The label (STRONG BUY / BUY / SIDEWAYS / SELL / STRONG SELL) is an experimental display classification, not a validated trading strategy or investment recommendation. Backtest and paper-test before relying on it.

## Release gates
1. Confirm the Dhan Data API subscription and the exact permitted endpoints/data entitlements.
2. Create backend credentials securely; never embed them in Android.
3. Verify live quote, option-chain, and historical candle responses against Dhan's current documentation.
4. Test expiry selection, ATM strike selection, missing data, stale data, market holidays, reconnects, and rate limits.
5. Keep the app in DEMO mode until all live-data checks pass.
6. Release a new APK only after a successful CI build and on-device smoke test.

## User setup
The user has a Dhan trading account but has not purchased the Data API subscription yet. Do not request or store passwords, PINs, TOTP codes, API secrets, or access tokens in chat.