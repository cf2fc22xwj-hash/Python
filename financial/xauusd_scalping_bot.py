"""
A rule-based XAUUSD scalping bot that narrates its decision process.

The goal is to emulate the thought process of a seasoned discretionary trader,
while remaining fully deterministic and testable.

The bot is NOT connected to any broker. It only analyzes price data.

Example:
>>> candles = [
...     Candle(2400.0, 2402.5, 2398.5, 2401.5),
...     Candle(2401.5, 2403.0, 2399.5, 2402.0),
...     Candle(2402.0, 2404.5, 2400.0, 2404.0),
...     Candle(2404.0, 2405.0, 2402.0, 2403.0),
...     Candle(2403.0, 2406.5, 2402.5, 2406.0),
...     Candle(2406.0, 2407.0, 2404.0, 2405.0),
...     Candle(2405.0, 2408.5, 2404.5, 2408.0),
...     Candle(2408.0, 2410.0, 2407.0, 2409.5),
...     Candle(2409.5, 2411.5, 2408.5, 2410.5),
...     Candle(2410.5, 2412.0, 2409.0, 2411.0),
...     Candle(2411.0, 2412.5, 2409.5, 2410.0),
...     Candle(2410.0, 2411.0, 2408.5, 2409.0),
...     Candle(2409.0, 2410.5, 2407.5, 2408.5),
...     Candle(2408.5, 2410.0, 2407.0, 2409.5),
...     Candle(2409.5, 2412.0, 2408.0, 2411.5),
... ]
>>> bot = XauUsdScalpingBot()
>>> analysis = bot.analyze(candles)
>>> analysis.action in {"buy", "sell", "hold"}
True
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import mean


@dataclass(frozen=True)
class Candle:
    open: float
    high: float
    low: float
    close: float


@dataclass(frozen=True)
class TradePlan:
    action: str
    entry: float | None
    stop_loss: float | None
    take_profit: float | None
    thoughts: tuple[str, ...]


class XauUsdScalpingBot:
    """
    A scalping bot tailored to XAUUSD (Gold) that narrates its reasoning.

    The strategy blends:
    - Short-term trend (EMA 9 vs EMA 21)
    - Momentum (RSI 14)
    - Volatility (ATR 14)
    - Structure (recent high/low range)
    """

    def __init__(self, risk_reward_ratio: float = 1.5) -> None:
        if risk_reward_ratio <= 0:
            raise ValueError("risk_reward_ratio must be > 0")
        self.risk_reward_ratio = risk_reward_ratio

    def analyze(self, candles: list[Candle]) -> TradePlan:
        if len(candles) < 15:
            raise ValueError("Need at least 15 candles for analysis")

        closes = [candle.close for candle in candles]
        highs = [candle.high for candle in candles]
        lows = [candle.low for candle in candles]

        ema_fast = _ema(closes, 9)
        ema_slow = _ema(closes, 21)
        rsi = _rsi(closes, 14)
        atr = _atr(highs, lows, closes, 14)
        recent_high = max(highs[-10:])
        recent_low = min(lows[-10:])
        last_close = closes[-1]

        thoughts: list[str] = []
        thoughts.append(
            "Checking short-term trend: EMA9 is "
            f"{ema_fast:.2f} vs EMA21 {ema_slow:.2f}."
        )

        trend_bias = "neutral"
        if ema_fast > ema_slow:
            trend_bias = "bullish"
            thoughts.append("Short-term flow is bullish; buyers have the edge.")
        elif ema_fast < ema_slow:
            trend_bias = "bearish"
            thoughts.append("Short-term flow is bearish; sellers control momentum.")
        else:
            thoughts.append("Trend is flat; expect choppy scalps only.")

        thoughts.append(f"RSI(14) sits near {rsi:.1f}.")
        if rsi >= 70:
            thoughts.append("Momentum is stretched; avoid chasing, look for fade.")
        elif rsi <= 30:
            thoughts.append("Momentum is oversold; expect snap-back bounces.")
        else:
            thoughts.append("Momentum is balanced; rely on structure for edge.")

        thoughts.append(
            f"ATR(14) around {atr:.2f} suggests current 1-bar risk size."
        )
        thoughts.append(
            f"Recent range: {recent_low:.2f} to {recent_high:.2f}."
        )

        action = "hold"
        entry = stop_loss = take_profit = None

        if trend_bias == "bullish" and last_close > ema_fast and rsi < 70:
            action = "buy"
            entry = last_close
            stop_loss = max(recent_low, last_close - atr)
            take_profit = entry + (entry - stop_loss) * self.risk_reward_ratio
            thoughts.append(
                "Price is holding above fast EMA; prefer buying pullbacks "
                "toward intraday support."
            )
        elif trend_bias == "bearish" and last_close < ema_fast and rsi > 30:
            action = "sell"
            entry = last_close
            stop_loss = min(recent_high, last_close + atr)
            take_profit = entry - (stop_loss - entry) * self.risk_reward_ratio
            thoughts.append(
                "Price is rejected below fast EMA; favor shorting retests of supply."
            )
        else:
            thoughts.append(
                "No clean alignment; patience preserves capital in scalping."
            )

        thoughts.append(
            "Execution rule: only trade if spread is tight and volatility is stable."
        )

        return TradePlan(
            action=action,
            entry=entry,
            stop_loss=stop_loss,
            take_profit=take_profit,
            thoughts=tuple(thoughts),
        )


def _ema(values: list[float], window: int) -> float:
    if window <= 0:
        raise ValueError("window must be > 0")
    if len(values) < window:
        return mean(values)
    alpha = 2 / (window + 1)
    ema_value = values[0]
    for value in values[1:]:
        ema_value = alpha * value + (1 - alpha) * ema_value
    return ema_value


def _rsi(values: list[float], window: int) -> float:
    if window <= 0:
        raise ValueError("window must be > 0")
    if len(values) <= window:
        return 50.0

    gains: list[float] = []
    losses: list[float] = []

    for previous, current in zip(values[:-1], values[1:]):
        change = current - previous
        gains.append(max(change, 0))
        losses.append(abs(min(change, 0)))

    avg_gain = mean(gains[-window:])
    avg_loss = mean(losses[-window:])

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _atr(
    highs: list[float], lows: list[float], closes: list[float], window: int
) -> float:
    if window <= 0:
        raise ValueError("window must be > 0")
    if len(highs) <= window:
        return max(highs) - min(lows)

    true_ranges = []
    for index in range(1, len(highs)):
        high = highs[index]
        low = lows[index]
        prev_close = closes[index - 1]
        true_range = max(high - low, abs(high - prev_close), abs(low - prev_close))
        true_ranges.append(true_range)
    return mean(true_ranges[-window:])


def suggest_position_size(
    account_balance: float,
    risk_percent: float,
    stop_loss_distance: float,
    point_value: float = 1.0,
) -> float:
    """
    Calculate position size based on fixed-fractional risk.

    :param account_balance: Total account equity.
    :param risk_percent: Percentage risk per trade (e.g., 0.5 for 0.5%).
    :param stop_loss_distance: Distance from entry to stop loss in points.
    :param point_value: Value of one point for the trading instrument.
    :return: Position size units.

    >>> round(suggest_position_size(10000, 0.5, 5, point_value=1.0), 2)
    10.0
    """
    if account_balance <= 0:
        raise ValueError("account_balance must be > 0")
    if risk_percent <= 0:
        raise ValueError("risk_percent must be > 0")
    if stop_loss_distance <= 0:
        raise ValueError("stop_loss_distance must be > 0")
    if point_value <= 0:
        raise ValueError("point_value must be > 0")

    risk_amount = account_balance * (risk_percent / 100)
    return risk_amount / (stop_loss_distance * point_value)


if __name__ == "__main__":
    import doctest

    doctest.testmod()

    sample_candles = [
        Candle(2400.0, 2401.5, 2398.5, 2400.5),
        Candle(2400.5, 2402.0, 2399.0, 2401.5),
        Candle(2401.5, 2403.5, 2400.0, 2402.5),
        Candle(2402.5, 2404.0, 2401.0, 2403.0),
        Candle(2403.0, 2405.0, 2401.5, 2404.5),
        Candle(2404.5, 2406.0, 2403.0, 2405.0),
        Candle(2405.0, 2407.0, 2404.0, 2406.0),
        Candle(2406.0, 2408.0, 2405.0, 2407.5),
        Candle(2407.5, 2409.0, 2406.5, 2408.0),
        Candle(2408.0, 2410.0, 2407.0, 2409.0),
        Candle(2409.0, 2411.0, 2408.0, 2410.5),
        Candle(2410.5, 2412.0, 2409.0, 2411.0),
        Candle(2411.0, 2413.0, 2410.0, 2412.5),
        Candle(2412.5, 2414.0, 2411.0, 2413.0),
        Candle(2413.0, 2415.0, 2412.0, 2414.5),
    ]

    bot = XauUsdScalpingBot()
    plan = bot.analyze(sample_candles)
    print("Action:", plan.action)
    print("Entry:", plan.entry)
    print("Stop:", plan.stop_loss)
    print("Take Profit:", plan.take_profit)
    print("Thoughts:")
    for thought in plan.thoughts:
        print("-", thought)
