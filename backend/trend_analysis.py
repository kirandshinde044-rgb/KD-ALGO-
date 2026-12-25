"""Experimental indicators for completed 5-minute candles; never places orders."""
from __future__ import annotations


def _ema(values: list[float], period: int) -> float | None:
    if len(values) < period:
        return None
    alpha = 2.0 / (period + 1)
    value = sum(values[:period]) / period
    for item in values[period:]:
        value = alpha * item + (1.0 - alpha) * value
    return value


def _rsi(closes: list[float], period: int = 14) -> float | None:
    if len(closes) <= period:
        return None
    changes = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = ((period - 1) * avg_gain + gains[i]) / period
        avg_loss = ((period - 1) * avg_loss + losses[i]) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def _adx(candles: list[dict], period: int = 14) -> float | None:
    if len(candles) < (period * 2 + 1):
        return None
    tr_values = []
    plus_dm_values = []
    minus_dm_values = []
    for i in range(1, len(candles)):
        current, previous = candles[i], candles[i - 1]
        up_move = current["high"] - previous["high"]
        down_move = previous["low"] - current["low"]
        plus_dm_values.append(up_move if up_move > down_move and up_move > 0 else 0.0)
        minus_dm_values.append(down_move if down_move > up_move and down_move > 0 else 0.0)
        tr_values.append(max(
            current["high"] - current["low"],
            abs(current["high"] - previous["close"]),
            abs(current["low"] - previous["close"]),
        ))

    smoothed_tr = sum(tr_values[:period])
    smoothed_plus = sum(plus_dm_values[:period])
    smoothed_minus = sum(minus_dm_values[:period])
    dx_values = []

    def add_dx():
        if smoothed_tr <= 0:
            dx_values.append(0.0)
            return
        plus_di = 100.0 * smoothed_plus / smoothed_tr
        minus_di = 100.0 * smoothed_minus / smoothed_tr
        denominator = plus_di + minus_di
        dx_values.append(100.0 * abs(plus_di - minus_di) / denominator if denominator else 0.0)

    add_dx()
    for i in range(period, len(tr_values)):
        smoothed_tr = smoothed_tr - smoothed_tr / period + tr_values[i]
        smoothed_plus = smoothed_plus - smoothed_plus / period + plus_dm_values[i]
        smoothed_minus = smoothed_minus - smoothed_minus / period + minus_dm_values[i]
        add_dx()

    if len(dx_values) < period:
        return None
    value = sum(dx_values[:period]) / period
    for dx in dx_values[period:]:
        value = ((period - 1) * value + dx) / period
    return value


def analyze_trend(candles: list[dict]) -> dict:
    """Classify trend from completed OHLC candles using EMA 9/21, RSI 14 and ADX 14."""
    if len(candles) < 30:
        return {
            "signal": "INSUFFICIENT_DATA",
            "description": "At least 30 completed 5-minute candles are needed.",
            "candles_used": len(candles),
            "ema9": None,
            "ema21": None,
            "rsi14": None,
            "adx14": None,
        }

    closes = [float(candle["close"]) for candle in candles]
    ema9 = _ema(closes, 9)
    ema21 = _ema(closes, 21)
    rsi14 = _rsi(closes, 14)
    adx14 = _adx(candles, 14)

    if None in (ema9, ema21, rsi14, adx14):
        signal = "INSUFFICIENT_DATA"
    elif adx14 < 18 or 45 < rsi14 < 55:
        signal = "SIDEWAYS"
    elif ema9 > ema21 and rsi14 >= 55 and adx14 >= 25:
        signal = "STRONG BUY"
    elif ema9 > ema21 and rsi14 >= 50:
        signal = "BUY"
    elif ema9 < ema21 and rsi14 <= 45 and adx14 >= 25:
        signal = "STRONG SELL"
    elif ema9 < ema21 and rsi14 <= 50:
        signal = "SELL"
    else:
        signal = "SIDEWAYS"

    return {
        "signal": signal,
        "description": "Experimental indicator only; not a validated strategy or trade instruction.",
        "candles_used": len(candles),
        "ema9": round(ema9, 4) if ema9 is not None else None,
        "ema21": round(ema21, 4) if ema21 is not None else None,
        "rsi14": round(rsi14, 2) if rsi14 is not None else None,
        "adx14": round(adx14, 2) if adx14 is not None else None,
    }
