"""Conservative snapshot-based option-chain bias; not a trade signal."""
from __future__ import annotations

from math import isfinite


def _number(value) -> float:
    try:
        result = float(value)
        return result if isfinite(result) and result > 0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def analyze_option_chain(payload: dict) -> dict:
    rows = payload.get("chain") or []
    spot = _number(payload.get("spot"))
    valid = [row for row in rows if isinstance(row, dict) and _number(row.get("strike")) > 0]
    if not spot or len(valid) < 5:
        return {
            "suggestion": "WAIT",
            "bias": "INSUFFICIENT_DATA",
            "confidence": 0,
            "pcr": None,
            "reason": "Not enough valid live option-chain strikes.",
            "checks": [],
            "caution": "Wait for a complete live option-chain snapshot.",
        }

    total_ce = sum(_number((row.get("ce") or {}).get("oi")) for row in valid)
    total_pe = sum(_number((row.get("pe") or {}).get("oi")) for row in valid)
    if total_ce <= 0 or total_pe <= 0:
        return {
            "suggestion": "WAIT",
            "bias": "INSUFFICIENT_OI",
            "confidence": 0,
            "pcr": None,
            "reason": "Call/Put open interest is missing or zero.",
            "checks": [],
            "caution": "No direction is issued when OI is incomplete.",
        }

    pcr = total_pe / total_ce
    atm = min(valid, key=lambda row: abs(_number(row.get("strike")) - spot))
    atm_ce = _number((atm.get("ce") or {}).get("ltp"))
    atm_pe = _number((atm.get("pe") or {}).get("ltp"))
    call_wall = max(valid, key=lambda row: _number((row.get("ce") or {}).get("oi")))
    put_wall = max(valid, key=lambda row: _number((row.get("pe") or {}).get("oi")))

    # Use a narrow band around spot so far OTM strikes do not dominate the decision.
    nearby = [row for row in valid if abs(_number(row.get("strike")) - spot) <= max(spot * 0.015, 1)]
    if len(nearby) < 3:
        nearby = sorted(valid, key=lambda row: abs(_number(row.get("strike")) - spot))[:5]
    near_ce = sum(_number((row.get("ce") or {}).get("oi")) for row in nearby)
    near_pe = sum(_number((row.get("pe") or {}).get("oi")) for row in nearby)
    near_pcr = near_pe / near_ce if near_ce else 0.0

    checks = []
    bullish = bearish = 0
    if pcr >= 1.20:
        bullish += 1
        checks.append("Overall PCR supports bullish bias.")
    elif pcr <= 0.80:
        bearish += 1
        checks.append("Overall PCR supports bearish bias.")
    else:
        checks.append("Overall PCR is neutral.")

    if near_pcr >= 1.15:
        bullish += 1
        checks.append("Near-ATM Put OI is stronger than Call OI.")
    elif 0 < near_pcr <= 0.85:
        bearish += 1
        checks.append("Near-ATM Call OI is stronger than Put OI.")
    else:
        checks.append("Near-ATM OI is balanced.")

    if atm_ce > 0 and atm_pe > 0:
        premium_ratio = atm_ce / atm_pe
        if premium_ratio >= 1.20:
            bullish += 1
            checks.append("ATM Call premium is stronger than ATM Put premium.")
        elif premium_ratio <= 0.80:
            bearish += 1
            checks.append("ATM Put premium is stronger than ATM Call premium.")
        else:
            checks.append("ATM premiums are balanced.")
    else:
        checks.append("ATM premium comparison unavailable.")

    if bullish >= 2 and bullish > bearish:
        suggestion, bias = "CE WATCH", "BULLISH_BIAS"
    elif bearish >= 2 and bearish > bullish:
        suggestion, bias = "PE WATCH", "BEARISH_BIAS"
    else:
        suggestion, bias = "WAIT", "MIXED_OR_NEUTRAL"

    confidence = min(85, 50 + 15 * abs(bullish - bearish)) if suggestion != "WAIT" else 0
    return {
        "suggestion": suggestion,
        "bias": bias,
        "confidence": confidence,
        "pcr": round(pcr, 2),
        "near_atm_pcr": round(near_pcr, 2),
        "atm_strike": _number(atm.get("strike")),
        "atm_ce_ltp": atm_ce or None,
        "atm_pe_ltp": atm_pe or None,
        "call_oi_resistance": _number(call_wall.get("strike")),
        "put_oi_support": _number(put_wall.get("strike")),
        "checks": checks,
        "reason": "Two or more independent snapshot checks agree." if suggestion != "WAIT" else "Option-chain checks do not agree strongly enough.",
        "caution": "Single OI snapshot only: OI buildup/unwinding and price trend are not confirmed. CE/PE WATCH is a directional bias, not an entry or order instruction.",
    }
