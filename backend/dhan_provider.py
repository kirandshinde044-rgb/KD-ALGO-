"""Read-only DhanHQ Data API adapter. Credentials stay on the server."""
from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class DhanAPIError(RuntimeError):
    pass


class DhanProvider:
    BASE_URL = "https://api.dhan.co/v2"

    def __init__(self, client_id: str, access_token: str, timeout: int = 12):
        if not client_id or not access_token:
            raise DhanAPIError("Dhan server credentials are not configured.")
        self.client_id = client_id
        self.access_token = access_token
        self.timeout = timeout

    def post(self, path: str, payload: dict) -> dict:
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            f"{self.BASE_URL}{path}",
            data=body,
            method="POST",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "access-token": self.access_token,
                "client-id": self.client_id,
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            # Upstream bodies are intentionally not forwarded: they may echo sensitive
            # request context. Keep the client-facing error small and non-sensitive.
            raise DhanAPIError(f"Dhan API returned HTTP {exc.code}.") from None
        except (URLError, TimeoutError, json.JSONDecodeError):
            raise DhanAPIError("Could not reach Dhan Data API or parse its response.") from None

        if not isinstance(result, dict) or result.get("status") != "success":
            remarks = result.get("remarks") if isinstance(result, dict) else None
            raise DhanAPIError(str(remarks or "Dhan Data API did not return success.")[:500])
        return result

    def index_ltp(self, instruments: dict[str, tuple[str, str]]) -> list[dict]:
        grouped: dict[str, list[int]] = {}
        for _, (segment, security_id) in instruments.items():
            grouped.setdefault(segment, []).append(int(security_id))

        response = self.post("/marketfeed/ltp", grouped)
        data = response.get("data") or {}
        rows = []
        for symbol, (segment, security_id) in instruments.items():
            quote = (data.get(segment) or {}).get(str(security_id))
            if not isinstance(quote, dict) or quote.get("last_price") is None:
                continue
            rows.append({
                "symbol": symbol,
                "last_price": float(quote["last_price"]),
                "provider": "DHAN",
                "mode": "LIVE",
            })
        if len(rows) != len(instruments):
            raise DhanAPIError("Dhan response was missing one or more configured index quotes.")
        return rows

    def option_chain(self, security_id: str, segment: str, expiry: str) -> dict:
        response = self.post("/optionchain", {
            "UnderlyingScrip": int(security_id),
            "UnderlyingSeg": segment,
            "Expiry": expiry,
        })
        data = response.get("data") or {}
        spot = data.get("last_price")
        chain = data.get("oc") or {}
        if spot is None or not chain:
            raise DhanAPIError("Dhan option-chain response did not contain spot/strike data.")

        strikes = []
        for strike_text, contracts in chain.items():
            try:
                strike = float(strike_text)
            except (TypeError, ValueError):
                continue
            contracts = contracts if isinstance(contracts, dict) else {}
            ce = contracts.get("ce") or {}
            pe = contracts.get("pe") or {}
            strikes.append({
                "strike": strike,
                "ce": {"ltp": ce.get("last_price"), "oi": ce.get("oi"), "previous_oi": ce.get("previous_oi"), "volume": ce.get("volume"), "security_id": ce.get("security_id")},
                "pe": {"ltp": pe.get("last_price"), "oi": pe.get("oi"), "previous_oi": pe.get("previous_oi"), "volume": pe.get("volume"), "security_id": pe.get("security_id")},
            })
        strikes.sort(key=lambda item: item["strike"])
        if not strikes:
            raise DhanAPIError("Dhan option-chain response contained no valid strikes.")
        atm = min(strikes, key=lambda item: abs(item["strike"] - float(spot)))
        ce_ltp, pe_ltp = atm["ce"]["ltp"], atm["pe"]["ltp"]
        return {
            "provider": "DHAN",
            "mode": "LIVE",
            "spot": float(spot),
            "expiry": expiry,
            "atm_strike": atm["strike"],
            "ce": atm["ce"],
            "pe": atm["pe"],
            "combined_atm_premium": (
                float(ce_ltp) + float(pe_ltp)
                if ce_ltp is not None and pe_ltp is not None else None
            ),
            "chain": strikes,
        }


    def intraday_candles(
        self,
        security_id: str,
        exchange_segment: str,
        instrument: str,
        from_date: str,
        to_date: str,
        interval: int = 5,
    ) -> list[dict]:
        """Fetch and normalize Dhan intraday OHLCV arrays into candle rows."""
        if interval not in {1, 5, 15, 25, 60}:
            raise DhanAPIError("Unsupported Dhan candle interval.")
        response = self.post("/charts/intraday", {
            "securityId": str(security_id),
            "exchangeSegment": exchange_segment,
            "instrument": instrument,
            "interval": interval,
            "oi": False,
            "fromDate": from_date,
            "toDate": to_date,
        })
        data = response.get("data") or {}
        fields = ("timestamp", "open", "high", "low", "close", "volume")
        arrays = {field: data.get(field) for field in fields}
        if any(not isinstance(values, list) for values in arrays.values()):
            raise DhanAPIError("Dhan historical response is missing candle arrays.")
        lengths = {len(values) for values in arrays.values()}
        if len(lengths) != 1 or not lengths or next(iter(lengths)) == 0:
            raise DhanAPIError("Dhan historical response contains inconsistent or empty candle arrays.")

        from datetime import datetime, timezone
        from zoneinfo import ZoneInfo
        ist = ZoneInfo("Asia/Kolkata")
        candles = []
        try:
            for index in range(len(arrays["timestamp"])):
                stamp = datetime.fromtimestamp(
                    int(arrays["timestamp"][index]), timezone.utc
                ).astimezone(ist)
                row = {
                    "timestamp": stamp.isoformat(),
                    "open": float(arrays["open"][index]),
                    "high": float(arrays["high"][index]),
                    "low": float(arrays["low"][index]),
                    "close": float(arrays["close"][index]),
                    "volume": int(arrays["volume"][index]),
                }
                if not all(__import__("math").isfinite(row[key]) for key in ("open", "high", "low", "close")):
                    raise ValueError("non-finite OHLC")
                if row["high"] < max(row["open"], row["close"], row["low"]) or row["low"] > min(row["open"], row["close"], row["high"]):
                    raise ValueError("invalid OHLC range")
                candles.append(row)
        except (TypeError, ValueError, OverflowError, OSError):
            raise DhanAPIError("Dhan historical response contains invalid candle values.") from None
        candles.sort(key=lambda candle: candle["timestamp"])
        return candles
