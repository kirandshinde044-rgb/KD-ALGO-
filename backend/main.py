"""KD ALGO read-only market-data API. No order-placement routes are exposed."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException, Query
from pydantic_settings import BaseSettings, SettingsConfigDict

from dhan_provider import DhanAPIError, DhanProvider
from trend_analysis import analyze_trend


class Settings(BaseSettings):
    app_env: str = "demo"
    dhan_client_id: str = ""
    dhan_access_token: str = ""
    dhan_nifty_security_id: str = ""
    dhan_banknifty_security_id: str = ""
    dhan_sensex_security_id: str = ""
    dhan_nifty_segment: str = "IDX_I"
    dhan_banknifty_segment: str = "IDX_I"
    dhan_sensex_segment: str = "IDX_I"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
app = FastAPI(title="KD ALGO API", version="0.2.0")


def provider() -> DhanProvider:
    return DhanProvider(settings.dhan_client_id, settings.dhan_access_token)


def live_configured() -> bool:
    return bool(
        settings.app_env.lower() == "live"
        and settings.dhan_client_id
        and settings.dhan_access_token
        and settings.dhan_nifty_security_id
        and settings.dhan_banknifty_security_id
        and settings.dhan_sensex_security_id
    )


@app.get("/v1/status")
def status():
    configured = bool(settings.dhan_client_id and settings.dhan_access_token)
    ready = live_configured()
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
            "Dhan settings are present. A successful market-data request is still required to verify the active Data API entitlement."
            if ready else
            "Demo mode. Configure Dhan Data API credentials and verified index security IDs server-side before enabling live mode."
        ),
    }


@app.get("/v1/market/indices")
def market_indices():
    if not live_configured():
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
            "indices": provider().index_ltp(instruments),
        }
    except DhanAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@app.get("/v1/options/chain")
def option_chain(
    underlying: str = Query(..., pattern="^(NIFTY|BANKNIFTY|SENSEX)$"),
    expiry: str = Query(..., min_length=10, max_length=10),
):
    if not live_configured():
        raise HTTPException(status_code=503, detail="Live option-chain data is not configured.")
    mapping = {
        "NIFTY": (settings.dhan_nifty_security_id, settings.dhan_nifty_segment),
        "BANKNIFTY": (settings.dhan_banknifty_security_id, settings.dhan_banknifty_segment),
        "SENSEX": (settings.dhan_sensex_security_id, settings.dhan_sensex_segment),
    }
    security_id, segment = mapping[underlying]
    try:
        result = provider().option_chain(security_id, segment, expiry)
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
) -> list[dict]:
    if not live_configured():
        raise HTTPException(status_code=503, detail="Live historical data is not configured.")
    start, end = _validated_date_range(from_date, to_date)
    try:
        return provider().intraday_candles(
            security_id, exchange_segment, instrument, start, end, interval
        )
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
):
    interval_minutes = int(interval[:-1])
    candles = _fetch_intraday(
        security_id, exchange_segment, instrument, interval_minutes, from_date, to_date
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
        selected_id, exchange_segment, instrument, 5, from_date, to_date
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
