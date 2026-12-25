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
            # Do not expose request headers or credentials in API errors/logs.
            try:
                detail = exc.read().decode("utf-8")[:500]
            except Exception:
                detail = "Dhan returned an HTTP error."
            raise DhanAPIError(f"Dhan API HTTP {exc.code}: {detail}") from None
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
                "ce": {"ltp": ce.get("last_price"), "oi": ce.get("oi"), "security_id": ce.get("security_id")},
                "pe": {"ltp": pe.get("last_price"), "oi": pe.get("oi"), "security_id": pe.get("security_id")},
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
