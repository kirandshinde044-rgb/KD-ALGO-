"""KD ALGO read-only market-data API. No order-placement routes are exposed."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import FastAPI, Header, HTTPException, Query
from pydantic_settings import BaseSettings, SettingsConfigDict

from dhan_provider import DhanAPIError, DhanProvider
from trend_analysis import analyze_trend
from option_analysis import analyze_option_chain


class Settings(BaseSettings):
    app_env: str = "demo"
    dhan_client_id: str = ""
    dhan_access_token: str = ""
    dhan_nifty_security_id: str = "13"
    dhan_banknifty_security_id: str = "25"
    dhan_sensex_security_id: str = "51"
    dhan_nifty_segment: str = "IDX_I"
    dhan_banknifty_segment: str = "IDX_I"
    dhan_sensex_segment: str = "IDX_I"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
app = FastAPI(title="KD ALGO API", version="0.2.0")


def provider(client_id: str | None = None, access_token: str | None = None) -> DhanProvider:
    return DhanProvider(client_id or settings.dhan_client_id, access_token or settings.dhan_access_token)


def live_configured(client_id: str | None = None, access_token: str | None = None) -> bool:
    credentials_present = bool(
        (client_id or settings.dhan_client_id)
        and (access_token or settings.dhan_access_token)
    )
    ids_present = bool(
        settings.dhan_nifty_security_id
        and settings.dhan_banknifty_security_id
        and settings.dhan_sensex_security_id
    )
    # App-supplied credentials are accepted per HTTPS request; server env credentials
    # still require APP_ENV=live. No credentials are persisted or logged by this API.
    app_credentials = bool(client_id and access_token)
    return bool(credentials_present and ids_present and (app_credentials or settings.app_env.lower() == "live"))


@app.get("/v1/status")
def status(
    x_dhan_client_id: str | None = Header(None),
    x_dhan_access_token: str | None = Header(None),
):
    configured = bool((x_dhan_client_id or settings.dhan_client_id) and (x_dhan_access_token or settings.dhan_access_token))
    ready = live_configured(x_dhan_client_id, x_dhan_access_token)
    return {
        "app": "KD ALGO",
        "mode": "LIVE_CONFIGURED" if ready else "DEMO",
        "provider": "DHAN" if configured else None,
        "credentials_configured": configured,
        "instrument_ids_configured": bool(
            settings.dhan_nifty_security_id
            and settings.dhan_banknifty_security_id
            and settings.dhan_sensex_security_id
        ),
        "server_time": datetime.now(timezone.utc).isoformat(),
        "message": (
            "Credentials and verified index IDs are present. A successful Dhan market-data request is still required to verify Data API entitlement."
            if ready else
            "Demo mode. Add Dhan credentials in the app and configure verified index security IDs on the backend."
        ),
    }



@app.get("/v1/test-connection")
def test_connection(
    x_dhan_client_id: str | None = Header(None),
    x_dhan_access_token: str | None = Header(None),
):
    if not x_dhan_client_id or not x_dhan_access_token:
        raise HTTPException(status_code=401, detail="Enter Dhan Client ID and Access Token in the app.")
    if not live_configured(x_dhan_client_id, x_dhan_access_token):
        raise HTTPException(status_code=503, detail="Dhan credentials or index instrument configuration is incomplete.")
    try:
        quotes = provider(x_dhan_client_id, x_dhan_access_token).index_ltp({
            "NIFTY 50": (settings.dhan_nifty_segment, settings.dhan_nifty_security_id),
            "BANK NIFTY": (settings.dhan_banknifty_segment, settings.dhan_banknifty_security_id),
            "SENSEX": (settings.dhan_sensex_segment, settings.dhan_sensex_security_id),
        })
        return {"app": "KD ALGO", "mode": "LIVE_CONFIGURED", "provider": "DHAN",
                "connection": "SUCCESS", "indices": quotes,
                "message": "Dhan Data API connection verified successfully."}
    except DhanAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None

@app.get("/v1/market/indices")
def market_indices(
    x_dhan_client_id: str | None = Header(None),
    x_dhan_access_token: str | None = Header(None),
):
    if not live_configured(x_dhan_client_id, x_dhan_access_token):
        raise HTTPException(
            status_code=503,
            detail="Live data is not configured. Add the active Dhan Data API credentials and verified index security IDs to server-side environment variables."
        )
    instruments = {
        "NIFTY 50": (settings.dhan_nifty_segment, settings.dhan_nifty_security_id),
        "BANK NIFTY": (settings.dhan_banknifty_segment, settings.dhan_banknifty_security_id),
        "SENSEX": (settings.dhan_sensex_segment, settings.dhan_sensex_security_id),
    }
    try:
        return {
            "provider": "DHAN",
            "mode": "LIVE",
            "server_time": datetime.now(timezone.utc).isoformat(),
            "indices": provider(x_dhan_client_id, x_dhan_access_token).index_ltp(instruments),
        }
    except DhanAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@app.get("/v1/options/chain")
def option_chain(
    underlying: str = Query(..., pattern="^(NIFTY|BANKNIFTY|SENSEX)$"),
    expiry: str = Query(..., min_length=10, max_length=10),
    x_dhan_client_id: str | None = Header(None),
    x_dhan_access_token: str | None = Header(None),
):
    if not live_configured(x_dhan_client_id, x_dhan_access_token):
        raise HTTPException(status_code=503, detail="Live option-chain data is not configured.")
    mapping = {
        "NIFTY": (settings.dhan_nifty_security_id, settings.dhan_nifty_segment),
        "BANKNIFTY": (settings.dhan_banknifty_security_id, settings.dhan_banknifty_segment),
        "SENSEX": (settings.dhan_sensex_security_id, settings.dhan_sensex_segment),
    }
    security_id, segment = mapping[underlying]
    try:
        result = provider(x_dhan_client_id, x_dhan_access_token).option_chain(security_id, segment, expiry)
        result["underlying"] = underlying
        return result
    except DhanAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


def _validated_date_range(from_date: str | None, to_date: str | None) -> tuple[str, str]:
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    try:
        end = date.fromisoformat(to_date) if to_date else today
        start = date.fromisoformat(from_date) if from_date else end - timedelta(days=6)
    except ValueError:
        raise HTTPException(status_code=400, detail="Dates must use YYYY-MM-DD format.") from None
    if start > end:
        raise HTTPException(status_code=400, detail="from_date must be on or before to_date.")
    if end > today:
        raise HTTPException(status_code=400, detail="to_date cannot be in the future.")
    if (end - start).days > 30:
        raise HTTPException(status_code=400, detail="Request at most 31 calendar days per call.")
    return start.isoformat(), end.isoformat()


def _fetch_intraday(
    security_id: str,
    exchange_segment: str,
    instrument: str,
    interval: int,
    from_date: str | None,
    to_date: str | None,
    client_id: str | None = None,
    access_token: str | None = None,
) -> list[dict]:
    if not live_configured(client_id, access_token):
        raise HTTPException(status_code=503, detail="Live historical data is not configured.")
    start, end = _validated_date_range(from_date, to_date)
    try:
        return provider(client_id, access_token).intraday_candles(
            security_id, exchange_segment, instrument, start, end, interval
        )
    except DhanAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@app.get("/v1/analysis/options-direction")
def options_direction(
    underlying: str = Query(..., pattern="^(NIFTY|BANKNIFTY|SENSEX)$"),
    expiry: str = Query(..., min_length=10, max_length=10),
    x_dhan_client_id: str | None = Header(None),
    x_dhan_access_token: str | None = Header(None),
):
    """Read-only, conservative option-chain bias; never an order instruction."""
    if not live_configured(x_dhan_client_id, x_dhan_access_token):
        raise HTTPException(status_code=503, detail="Live option-chain data is not configured.")
    mapping = {
        "NIFTY": (settings.dhan_nifty_security_id, settings.dhan_nifty_segment),
        "BANKNIFTY": (settings.dhan_banknifty_security_id, settings.dhan_banknifty_segment),
        "SENSEX": (settings.dhan_sensex_security_id, settings.dhan_sensex_segment),
    }
    security_id, segment = mapping[underlying]
    try:
        chain = provider(x_dhan_client_id, x_dhan_access_token).option_chain(security_id, segment, expiry)
        analysis = analyze_option_chain(chain)
        return {
            "provider": "DHAN",
            "mode": "LIVE",
            "underlying": underlying,
            "expiry": expiry,
            "spot": chain["spot"],
            "analysis": analysis,
            "read_only": True,
        }
    except DhanAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@app.get("/v1/history/candles")
def history_candles(
    security_id: str = Query(..., min_length=1),
    interval: str = Query("5m", pattern="^(1m|5m|15m|25m|60m)$"),
    exchange_segment: str = Query("IDX_I"),
    instrument: str = Query("INDEX"),
    from_date: str | None = None,
    to_date: str | None = None,
    x_dhan_client_id: str | None = Header(None),
    x_dhan_access_token: str | None = Header(None),
):
    interval_minutes = int(interval[:-1])
    candles = _fetch_intraday(
        security_id, exchange_segment, instrument, interval_minutes, from_date, to_date,
        x_dhan_client_id, x_dhan_access_token
    )
    return {
        "provider": "DHAN",
        "mode": "LIVE",
        "interval": interval,
        "candles": candles,
        "count": len(candles),
    }


@app.get("/v1/analysis/trend")
def trend_analysis(
    underlying: str = Query("NIFTY", pattern="^(NIFTY|BANKNIFTY|SENSEX)$"),
    security_id: str | None = Query(None, min_length=1),
    exchange_segment: str = Query("IDX_I"),
    instrument: str = Query("INDEX"),
    from_date: str | None = None,
    to_date: str | None = None,
    x_dhan_client_id: str | None = Header(None),
    x_dhan_access_token: str | None = Header(None),
):
    configured_ids = {
        "NIFTY": settings.dhan_nifty_security_id,
        "BANKNIFTY": settings.dhan_banknifty_security_id,
        "SENSEX": settings.dhan_sensex_security_id,
    }
    selected_id = security_id or configured_ids[underlying]
    if not selected_id:
        raise HTTPException(status_code=503, detail="Selected index security ID is not configured.")
    candles = _fetch_intraday(
        selected_id, exchange_segment, instrument, 5, from_date, to_date,
        x_dhan_client_id, x_dhan_access_token
    )
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    completed = [
        candle for candle in candles
        if datetime.fromisoformat(candle["timestamp"]) + timedelta(minutes=5) <= now
    ]
    analysis = analyze_trend(completed)
    return {
        "provider": "DHAN",
        "mode": "LIVE",
        "timeframe": "5m",
        "underlying": underlying,
        "completed_candles_only": True,
        "last_completed_candle": completed[-1] if completed else None,
        "analysis": analysis,
    }


# XM MT5 read-only feed. In-memory snapshots are cleared when the service restarts.
import os
from time import time as _unix_time

_xm_snapshots: dict[str, dict] = {}


@app.post("/v1/xm/ingest")
def xm_ingest(payload: dict, x_kd_xm_token: str | None = Header(None)):
    expected = os.getenv("KD_XM_INGEST_TOKEN", "")
    if not expected or not x_kd_xm_token or x_kd_xm_token != expected:
        raise HTTPException(status_code=401, detail="XM feed authentication failed.")
    symbols = payload.get("symbols")
    if not isinstance(symbols, list):
        raise HTTPException(status_code=400, detail="symbols must be an array.")
    accepted = []
    now = _unix_time()
    for row in symbols:
        if not isinstance(row, dict) or row.get("symbol") not in {"XAUUSD", "XAUEUR"}:
            continue
        try:
            bid, ask = float(row["bid"]), float(row["ask"])
            candles = row.get("candles", [])
            if bid <= 0 or ask <= 0 or ask < bid or not isinstance(candles, list):
                continue
            clean = []
            for candle in candles[-120:]:
                if not isinstance(candle, dict):
                    continue
                item = {key: float(candle[key]) for key in ("open", "high", "low", "close")}
                item["timestamp"] = str(candle["timestamp"])
                item["volume"] = int(candle.get("volume", 0))
                if item["high"] < max(item["open"], item["close"], item["low"]) or item["low"] > min(item["open"], item["close"], item["high"]):
                    raise ValueError("Invalid OHLC")
                clean.append(item)
            _xm_snapshots[row["symbol"]] = {
                "symbol": row["symbol"], "bid": bid, "ask": ask,
                "price": (bid + ask) / 2,
                "source": "XM MT5", "received_at": datetime.now(timezone.utc).isoformat(),
                "received_unix": now, "candles": clean,
            }
            accepted.append(row["symbol"])
        except (KeyError, TypeError, ValueError):
            continue
    if not accepted:
        raise HTTPException(status_code=400, detail="No valid XAUUSD/XAUEUR market rows received.")
    return {"accepted": accepted, "received_at": datetime.now(timezone.utc).isoformat(), "read_only": True}


@app.get("/v1/xm/market")
def xm_market():
    now = _unix_time()
    output = []
    for symbol in ("XAUUSD", "XAUEUR"):
        row = _xm_snapshots.get(symbol)
        if not row:
            output.append({"symbol": symbol, "status": "WAITING_FOR_MT5", "suggestion": "WAIT"})
            continue
        age = max(0, int(now - row["received_unix"]))
        analysis = analyze_trend(row["candles"])
        fresh = age <= 180
        signal = analysis.get("signal", "INSUFFICIENT_DATA")
        if not fresh or signal in {"INSUFFICIENT_DATA", "SIDEWAYS"}:
            suggestion = "WAIT"
        elif signal in {"STRONG BUY", "BUY"}:
            suggestion = "BUY"
        elif signal in {"STRONG SELL", "SELL"}:
            suggestion = "SELL"
        else:
            suggestion = "WAIT"
        candles = row["candles"]
        recent = candles[-20:]
        output.append({
            "symbol": symbol, "status": "LIVE" if fresh else "STALE",
            "price": row["price"], "bid": row["bid"], "ask": row["ask"],
            "source": row["source"], "received_at": row["received_at"],
            "age_seconds": age, "suggestion": suggestion, "analysis": analysis,
            "support": min((c["low"] for c in recent), default=None),
            "resistance": max((c["high"] for c in recent), default=None),
            "timeframe": "M5",
        })
    return {"provider": "XM MT5", "read_only": True, "server_time": datetime.now(timezone.utc).isoformat(), "markets": output}
