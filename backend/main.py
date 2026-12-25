"""KD ALGO read-only API scaffold. Dhan credentials must remain server-side."""
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "demo"
    dhan_client_id: str = ""
    dhan_access_token: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
app = FastAPI(title="KD ALGO API", version="0.1.0")


@app.get("/v1/status")
def status():
    configured = bool(settings.dhan_client_id and settings.dhan_access_token)
    return {
        "app": "KD ALGO",
        "mode": "LIVE" if settings.app_env.lower() == "live" and configured else "DEMO",
        "provider": "DHAN" if configured else None,
        "credentials_configured": configured,
        "server_time": datetime.now(timezone.utc).isoformat(),
        "message": "Provider adapter and subscription verification are required before live data is enabled."
    }


@app.get("/v1/market/indices")
def market_indices():
    # Deliberately do not fabricate prices or label placeholders as live.
    raise HTTPException(
        status_code=503,
        detail="Market data is not connected. Activate the Dhan Data API and complete the server-side provider adapter."
    )


@app.get("/v1/options/chain")
def option_chain(underlying: str, expiry: str):
    if underlying.upper() not in {"NIFTY", "BANKNIFTY", "SENSEX"}:
        raise HTTPException(status_code=400, detail="Unsupported underlying.")
    if not expiry.strip():
        raise HTTPException(status_code=400, detail="Expiry is required.")
    raise HTTPException(
        status_code=503,
        detail="Option-chain data is not connected. No demo values are returned as live data."
    )


@app.get("/v1/history/candles")
def history_candles(security_id: str, interval: str = "5m"):
    if interval not in {"1m", "5m", "15m", "day"}:
        raise HTTPException(status_code=400, detail="Unsupported interval.")
    if not security_id.strip():
        raise HTTPException(status_code=400, detail="security_id is required.")
    raise HTTPException(
        status_code=503,
        detail="Historical data provider is not connected."
    )
