# KD ALGO

Personal Android market dashboard for NIFTY 50, BANK NIFTY and SENSEX.

## Current stage
This is the initial Android project scaffold. The dashboard is clearly marked **DEMO MODE** until a verified market-data provider is connected. No live prices or trading signals are supplied by this starter version.

## Planned features
- Index overview for NIFTY 50, BANK NIFTY and SENSEX
- KD Trend labels: STRONG BUY, BUY, SIDEWAYS, SELL, STRONG SELL
- ATM CE/PE premium and combined ATM cost
- Historical chart and settings
- Refresh target: one minute, subject to provider limits

## Proposed KD Trend v1 (not validated)
EMA 9/21, RSI 14 and ADX 14 on completed 5-minute candles. This is an experimental indicator specification, not a proven trading strategy or investment advice.

## Build
Open this project in Android Studio (JDK 17, Android SDK 35) and let Gradle sync. The project does not yet include a market-data API key or live-data backend.
