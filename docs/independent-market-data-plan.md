# KD ALGO — Independent market-data integration plan

## Current verified state

- The Android app currently calls the hosted KD ALGO API at `kd-algo-api-uya5.onrender.com`.
- The current Android source still contains Dhan-specific request headers and labels. This is legacy integration code and does **not** satisfy the agreed independent-provider direction.
- The app must remain visibly in DEMO mode unless the backend reports verified live data and returns valid timestamps/source metadata.
- No TrueData subscription, API credentials, or permission to consume its feed is assumed.

## Target architecture

```
Android app
  -> KD ALGO backend (HTTPS; app has no provider secrets)
       -> Independent licensed market-data provider (TrueData evaluation)
       -> Normalize index quotes, option chain and historical candles
       -> Calculate CIO-style and KD Trend signals
  <- normalized response + source + exchange timestamp + live/demo status
```

Provider credentials belong only in backend environment secrets. Never put them in Kotlin source, Android resources, BuildConfig, APK assets, logs, or user-visible settings.

## Provider evaluation checklist

Before enabling a provider, verify directly from its current contract and documentation:

1. India index spot coverage for NIFTY 50, BANK NIFTY and SENSEX.
2. Derivatives/option-chain coverage, including strike, expiry, CE/PE bid/ask or LTP, and timestamps.
3. Historical OHLCV candles sufficient to calculate EMA 9/21, RSI 14 and ADX 14 on completed 5-minute candles.
4. WebSocket or REST delivery, permitted refresh frequency, rate limits and reconnect behavior.
5. Commercial/personal-use licensing, redistribution/display restrictions, exchange fees, uptime and support.
6. Whether one-minute refresh is permitted for every required endpoint.

Do not infer any of these from a marketing page; record the exact plan and written provider confirmation before implementation.

## Backend API contract for the Android client

- `GET /v1/status`: `mode` (`DEMO` or `LIVE_CONFIGURED`), provider name, server time, last successful feed time, and health state.
- `GET /v1/market/indices`: normalized index symbol, last price, change, change percent, exchange timestamp, source, and freshness state.
- `GET /v1/options/chain?underlying=NIFTY&expiry=...`: expiry, underlying spot, ATM strike, CE/PE premiums, premium changes, combined ATM cost, exchange timestamp and source.
- `GET /v1/analysis/trend?underlying=NIFTY&timeframe=5m`: separate CIO-style and KD Trend results, indicator values, candle close timestamp, candles used, and data freshness.
- `GET /v1/history?underlying=NIFTY&timeframe=5m&range=1d`: timestamped OHLCV candles with source metadata.

All endpoints must return an explicit demo/live marker. The Android client must reject stale or incomplete data for a LIVE label and display the last update time. A transport success alone is not proof of live market data.

## Signal definition (experimental)

KD Trend v1 is proposed as EMA 9/21 + RSI 14 + ADX 14 on completed 5-minute candles. It is unvalidated and must be backtested and paper-tested before being described as reliable. Keep the legacy-style CIO trend as a separate output; do not merge the two labels.

## Next implementation gate

First evaluate a specific TrueData plan against the checklist and confirm the existing backend's source/configuration. Then replace the Dhan-specific client path with the normalized KD ALGO backend contract. Keep all provider authentication server-side.


## Public TrueData capability check (25 Dec 2026)

A first-pass review of TrueData's public product and support pages indicates that the product family advertises NSE and BSE indices, NSE/BSE futures and options, real-time WebSocket feeds, REST chart data, option-chain/Greeks endpoints, and 1-minute and 5-minute historical bars. Its support material describes up to six months of intraday bar history and separate request limits for historical REST calls. These are product-level claims, not confirmation that a particular account/subscription has each entitlement.

Important gating points:
- Confirm the exact NIFTY, BANK NIFTY and SENSEX index symbols and the required NSE/BSE F&O segments are included in the quoted API plan.
- Confirm live option-chain entitlement and expiry/strike fields for all three underlyings.
- Confirm one-minute polling is allowed for the specific REST endpoints; prefer the streaming feed for continuously updated quotes, and do not poll the option-chain endpoint on an assumed cadence.
- Obtain written confirmation of personal/internal Android display and analysis rights, applicable exchange fees, trial access and all plan costs.
- TrueData's published terms restrict redistribution and virtual-trading/simulation use. KD ALGO must remain a private single-user analysis tool unless the provider and exchanges explicitly approve any broader use.

Public references:
- https://www.truedata.in/products/marketdataapi
- https://feedback.truedata.in/knowledge-base/article/getting-started-with-truedata-market-data-api
- https://feedback.truedata.in/knowledge-base/article/historical-data-availability-through-rest-api
