# KD ALGO backend (starter)

This is a **read-only API scaffold**, not a live Dhan integration yet.

## Run locally
1. Use Python 3.10+.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and keep it local.
4. Run: `uvicorn main:app --reload`
5. Open `/docs` for the API schema.

## Security
- Never put Dhan client secrets/access tokens in the Android APK, GitHub source, screenshots, or chat.
- Put credentials only in server-side environment secrets.
- Do not enable LIVE mode until the active Dhan Data API entitlement, endpoint schemas, rate limits, and data freshness have been verified.
- This scaffold intentionally returns HTTP 503 for market endpoints rather than inventing prices.

## Planned read-only routes
- `GET /v1/status`
- `GET /v1/market/indices`
- `GET /v1/options/chain?underlying=NIFTY&expiry=YYYY-MM-DD`
- `GET /v1/history/candles?security_id=...&interval=5m`

Dhan API docs: https://docs.dhanhq.co/docs/api/dhanhq-api
