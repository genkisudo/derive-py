"""IV-vs-RV Volatility Regime Filter and Asymmetric Delta Skew for 0DTE options."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

SECONDS_PER_YEAR = 365.25 * 86400.0
TrendRegime = Literal["UP", "DOWN", "NEUTRAL"]


@dataclass(frozen=True)
class RegimeConfig:
    """Configuration for rolling realized volatility gating and trend-based delta skew."""

    enabled: bool = True
    rv_window_sec: float = 7200.0  # 2-hour rolling window
    sample_interval_sec: float = 15.0  # Minimum spacing between RV samples (avoids tick noise)
    min_samples: int = 4  # Minimum price points before RV is considered warmed up
    min_iv_rv_ratio: Decimal = Decimal("1.20")  # Require IV >= 1.20x RV to sell 0DTE vol
    allow_entries_during_warmup: bool = False  # Wait for RV warmup before opening new shorts

    # Asymmetric delta skew based on rolling underlying trend
    trend_threshold_pct: Decimal = Decimal("0.01")  # +/-1.0% move over window triggers skew
    skew_delta_shift: Decimal = Decimal("0.03")  # Shift riskier side 0.03 further OTM, safer side +0.03
    min_clamped_delta: Decimal = Decimal("0.05")
    max_clamped_delta: Decimal = Decimal("0.30")


@dataclass(frozen=True)
class RegimeDecision:
    """Evaluated volatility & trend regime for an underlying at a point in time."""

    allow_new_entries: bool
    reason: str
    is_warmed_up: bool
    realized_vol: Decimal | None
    implied_vol: Decimal | None
    iv_rv_ratio: Decimal | None
    trend: TrendRegime
    trend_return_pct: Decimal | None
    call_delta_range: tuple[Decimal, Decimal]
    put_delta_range: tuple[Decimal, Decimal]


class VolatilityRegimeTracker:
    """Tracks rolling realized volatility and underlying trend from live index_price ticks."""

    def __init__(self, config: RegimeConfig | None = None):
        self.config = config or RegimeConfig()
        # underlying -> deque of (timestamp_sec, price_float)
        self._samples: dict[str, deque[tuple[float, float]]] = {}

    def record_price(self, underlying: str, timestamp_sec: float, index_price: Decimal) -> None:
        """Record a new underlying index price sample if sample_interval_sec has elapsed."""
        price_f = float(index_price)
        if price_f <= 0.0:
            return

        key = underlying.upper()
        buf = self._samples.setdefault(key, deque())

        if buf and (timestamp_sec - buf[-1][0]) < self.config.sample_interval_sec:
            return

        buf.append((timestamp_sec, price_f))
        cutoff = timestamp_sec - self.config.rv_window_sec
        while len(buf) > 2 and buf[0][0] < cutoff:
            buf.popleft()

    def compute_rv(self, underlying: str) -> Decimal | None:
        """Compute annualized rolling realized volatility from log-returns."""
        buf = self._samples.get(underlying.upper())
        if not buf or len(buf) < self.config.min_samples:
            return None

        sum_sq_over_dt = 0.0
        n_returns = 0
        for i in range(1, len(buf)):
            t0, p0 = buf[i - 1]
            t1, p1 = buf[i]
            dt = t1 - t0
            if dt <= 0.0 or p0 <= 0.0 or p1 <= 0.0:
                continue
            log_ret = math.log(p1 / p0)
            sum_sq_over_dt += (log_ret * log_ret) / dt
            n_returns += 1

        if n_returns == 0:
            return None

        annualized_var = (sum_sq_over_dt / n_returns) * SECONDS_PER_YEAR
        rv = math.sqrt(max(annualized_var, 0.0))
        return Decimal(f"{rv:.6f}")

    def compute_trend(self, underlying: str) -> tuple[TrendRegime, Decimal | None]:
        """Compute rolling return and classify as UP, DOWN, or NEUTRAL."""
        buf = self._samples.get(underlying.upper())
        if not buf or len(buf) < 2:
            return "NEUTRAL", None

        p_start = buf[0][1]
        p_end = buf[-1][1]
        if p_start <= 0.0:
            return "NEUTRAL", None

        ret = Decimal(f"{(p_end - p_start) / p_start:.6f}")
        if ret >= self.config.trend_threshold_pct:
            return "UP", ret
        if ret <= -self.config.trend_threshold_pct:
            return "DOWN", ret
        return "NEUTRAL", ret

    def _skewed_delta_ranges(
        self,
        base_min: Decimal,
        base_max: Decimal,
        trend: TrendRegime,
    ) -> tuple[tuple[Decimal, Decimal], tuple[Decimal, Decimal]]:
        shift = self.config.skew_delta_shift
        lo_cap = self.config.min_clamped_delta
        hi_cap = self.config.max_clamped_delta

        def _shift(d_min: Decimal, d_max: Decimal, delta: Decimal) -> tuple[Decimal, Decimal]:
            new_min = max(lo_cap, min(hi_cap, d_min + delta))
            new_max = max(new_min, min(hi_cap, d_max + delta))
            return (new_min, new_max)

        if trend == "UP":
            # Rallying: push calls further OTM, allow puts closer to ATM
            return _shift(base_min, base_max, -shift), _shift(base_min, base_max, shift)
        if trend == "DOWN":
            # Selling off: allow calls closer to ATM, push puts further OTM
            return _shift(base_min, base_max, shift), _shift(base_min, base_max, -shift)
        return (base_min, base_max), (base_min, base_max)

    def evaluate(
        self,
        *,
        underlying: str,
        implied_vol: Decimal | None,
        base_delta_min: Decimal,
        base_delta_max: Decimal,
    ) -> RegimeDecision:
        """Evaluate whether new short 0DTE entries are allowed and return skewed delta bands."""
        base_range = (base_delta_min, base_delta_max)
        if not self.config.enabled:
            return RegimeDecision(
                allow_new_entries=True,
                reason="regime filter disabled",
                is_warmed_up=True,
                realized_vol=None,
                implied_vol=implied_vol,
                iv_rv_ratio=None,
                trend="NEUTRAL",
                trend_return_pct=None,
                call_delta_range=base_range,
                put_delta_range=base_range,
            )

        rv = self.compute_rv(underlying)
        trend, trend_ret = self.compute_trend(underlying)
        call_range, put_range = self._skewed_delta_ranges(base_delta_min, base_delta_max, trend)

        if rv is None:
            if self.config.allow_entries_during_warmup:
                return RegimeDecision(
                    allow_new_entries=True,
                    reason="RV warming up (entries allowed)",
                    is_warmed_up=False,
                    realized_vol=None,
                    implied_vol=implied_vol,
                    iv_rv_ratio=None,
                    trend=trend,
                    trend_return_pct=trend_ret,
                    call_delta_range=call_range,
                    put_delta_range=put_range,
                )
            return RegimeDecision(
                allow_new_entries=False,
                reason=f"RV warming up (<{self.config.min_samples} samples)",
                is_warmed_up=False,
                realized_vol=None,
                implied_vol=implied_vol,
                iv_rv_ratio=None,
                trend=trend,
                trend_return_pct=trend_ret,
                call_delta_range=call_range,
                put_delta_range=put_range,
            )

        if implied_vol is None or implied_vol <= Decimal("0"):
            return RegimeDecision(
                allow_new_entries=False,
                reason="missing option IV",
                is_warmed_up=True,
                realized_vol=rv,
                implied_vol=implied_vol,
                iv_rv_ratio=None,
                trend=trend,
                trend_return_pct=trend_ret,
                call_delta_range=call_range,
                put_delta_range=put_range,
            )

        if rv == Decimal("0"):
            return RegimeDecision(
                allow_new_entries=True,
                reason=f"calm regime (RV=0, IV={implied_vol:.2%}, trend={trend})",
                is_warmed_up=True,
                realized_vol=rv,
                implied_vol=implied_vol,
                iv_rv_ratio=None,
                trend=trend,
                trend_return_pct=trend_ret,
                call_delta_range=call_range,
                put_delta_range=put_range,
            )

        ratio = (implied_vol / rv).quantize(Decimal("0.01"))
        if ratio < self.config.min_iv_rv_ratio:
            return RegimeDecision(
                allow_new_entries=False,
                reason=(
                    f"high-RV regime: IV/RV={ratio} < {self.config.min_iv_rv_ratio} "
                    f"(IV={implied_vol:.2%}, RV={rv:.2%})"
                ),
                is_warmed_up=True,
                realized_vol=rv,
                implied_vol=implied_vol,
                iv_rv_ratio=ratio,
                trend=trend,
                trend_return_pct=trend_ret,
                call_delta_range=call_range,
                put_delta_range=put_range,
            )

        return RegimeDecision(
            allow_new_entries=True,
            reason=(
                f"favorable VRP: IV/RV={ratio} >= {self.config.min_iv_rv_ratio} "
                f"(IV={implied_vol:.2%}, RV={rv:.2%}, trend={trend})"
            ),
            is_warmed_up=True,
            realized_vol=rv,
            implied_vol=implied_vol,
            iv_rv_ratio=ratio,
            trend=trend,
            trend_return_pct=trend_ret,
            call_delta_range=call_range,
            put_delta_range=put_range,
        )
