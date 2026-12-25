"""KD ALGO read-only market-data API. No order-placement routes are exposed."""
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Query
from pydantic_settings import BaseSettings, SettingsConfigDict

from dhan_provider import DhanAPIError, DhanProvider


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


@app.get("/v1/history/candles")
def history_candles(security_id: str, interval: str = "5m"):
    # Historical candles will be enabled after the index/instrument master mapping is verified.
    if interval not in {"1m", "5m", "15m", "day"}:
        raise HTTPException(status_code=400, detail="Unsupported interval.")
    if not security_id.strip():
        raise HTTPException(status_code=400, detail="security_id is required.")
    raise HTTPException(status_code=503, detail="Historical candle adapter is pending instrument-master verification.")
