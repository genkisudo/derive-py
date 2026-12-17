"""Derive v3 Risk Universe, Manager, and Options Instrument selection utilities.

Implements the universe-first selection rules from:
https://docs.derive.xyz/trading/managers-and-risk-universes
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, Sequence

from msgspec import UNSET

from derive_py.data_types.generated_models import (
    AssetType,
    Instrument,
    ManagerCollateral,
    RiskUniverse,
)
from derive_py.data_types.generated_models import (
    Subaccount as SubaccountState,
)

FALLBACK_UNIVERSE_ID = 0


@dataclass(frozen=True)
class ResolvedManager:
    """A validated (RiskUniverse, RiskUniverseManager, ManagerCollateral) tuple for options trading."""

    risk_universe_id: int
    universe_name: str
    manager_id: int
    margin_type: str
    instruments: tuple[str, ...]
    collateral: ManagerCollateral | None = None


class RiskUniverseError(RuntimeError):
    """Raised when no compatible Risk Universe / Manager is found or a subaccount cannot trade options."""


def _unwrap_str(val: object, default: str = "") -> str:
    if val is UNSET or val is None:
        return default
    return str(val)


def _margin_type_str(margin_type: object) -> str:
    if hasattr(margin_type, "value"):
        return str(getattr(margin_type, "value"))
    return str(margin_type)


def _has_positive_margin_credit(collateral: ManagerCollateral) -> bool:
    """Return True if the collateral grants non-zero initial margin credit under this manager."""
    try:
        return Decimal(str(collateral.im_discount)) > Decimal("0")
    except Exception:
        return False


def resolve_option_manager(
    universes: Sequence[RiskUniverse],
    *,
    underlying: str,
    collateral: str = "USDC",
    margin_type: str | None = None,
    require_margin_credit: bool = True,
) -> ResolvedManager:
    """Select the Risk Universe and Manager that supports trading `<underlying>-OPTION` with `<collateral>`.

    Follows Derive v3's universe-first flow:
    1. Skips the fallback universe (`risk_universe_id == 0`), which supports no trading.
    2. Filters managers whose `instruments` include `<UNDERLYING>-OPTION`.
    3. Filters managers whose `collaterals` include `<collateral>` (with `im_discount > 0` by default).
    4. Optionally filters by `margin_type` (e.g. `"SM"` or `"PM2"`).
    """
    option_family = f"{underlying.upper()}-OPTION"
    target_collateral = collateral.upper()
    target_margin = margin_type.upper() if margin_type else None

    for universe in universes:
        if universe.risk_universe_id == FALLBACK_UNIVERSE_ID:
            continue

        u_name = _unwrap_str(universe.name, f"universe-{universe.risk_universe_id}")
        for manager in universe.managers:
            m_type = _margin_type_str(manager.margin_type)
            if target_margin and m_type.upper() != target_margin:
                continue
            if option_family not in manager.instruments:
                continue

            matched_col = next(
                (c for c in manager.collaterals if c.name.upper() == target_collateral),
                None,
            )
            if matched_col is None:
                continue
            if require_margin_credit and not _has_positive_margin_credit(matched_col):
                continue

            return ResolvedManager(
                risk_universe_id=universe.risk_universe_id,
                universe_name=u_name,
                manager_id=manager.manager_id,
                margin_type=m_type,
                instruments=tuple(manager.instruments),
                collateral=matched_col,
            )

    margin_hint = f" with margin_type={margin_type}" if margin_type else ""
    raise RiskUniverseError(
        f"No non-fallback manager found for {option_family} with collateral {target_collateral}{margin_hint}."
    )


def list_option_managers(
    universes: Sequence[RiskUniverse],
    *,
    underlying: str | None = None,
) -> list[ResolvedManager]:
    """Return all non-fallback managers that support options (optionally filtered by underlying)."""
    target_family = f"{underlying.upper()}-OPTION" if underlying else None
    results: list[ResolvedManager] = []

    for universe in universes:
        if universe.risk_universe_id == FALLBACK_UNIVERSE_ID:
            continue
        u_name = _unwrap_str(universe.name, f"universe-{universe.risk_universe_id}")
        for manager in universe.managers:
            option_families = [i for i in manager.instruments if i.endswith("-OPTION")]
            if not option_families:
                continue
            if target_family and target_family not in manager.instruments:
                continue
            primary_col = manager.collaterals[0] if manager.collaterals else None
            results.append(
                ResolvedManager(
                    risk_universe_id=universe.risk_universe_id,
                    universe_name=u_name,
                    manager_id=manager.manager_id,
                    margin_type=_margin_type_str(manager.margin_type),
                    instruments=tuple(manager.instruments),
                    collateral=primary_col,
                )
            )
    return results


def validate_subaccount_for_options(
    subaccount_state: SubaccountState,
    universes: Sequence[RiskUniverse],
    *,
    underlying: str,
) -> ResolvedManager:
    """Verify that an existing subaccount's manager & risk universe can trade `<underlying>-OPTION`.

    Prevents cross-universe order rejections and catches fallback-universe subaccounts early.
    """
    if subaccount_state.risk_universe_id == FALLBACK_UNIVERSE_ID:
        raise RiskUniverseError(
            f"Subaccount {subaccount_state.subaccount_id} belongs to fallback universe 0, "
            "which does not support trading. Transfer funds to a trading subaccount first."
        )

    option_family = f"{underlying.upper()}-OPTION"
    for universe in universes:
        if universe.risk_universe_id != subaccount_state.risk_universe_id:
            continue
        u_name = _unwrap_str(universe.name, f"universe-{universe.risk_universe_id}")
        for manager in universe.managers:
            if manager.manager_id != subaccount_state.manager_id:
                continue
            if option_family not in manager.instruments:
                raise RiskUniverseError(
                    f"Subaccount {subaccount_state.subaccount_id} (universe={u_name}, "
                    f"manager_id={manager.manager_id}) supports {list(manager.instruments)}, "
                    f"not {option_family}."
                )
            primary_col = manager.collaterals[0] if manager.collaterals else None
            return ResolvedManager(
                risk_universe_id=universe.risk_universe_id,
                universe_name=u_name,
                manager_id=manager.manager_id,
                margin_type=_margin_type_str(manager.margin_type),
                instruments=tuple(manager.instruments),
                collateral=primary_col,
            )

    raise RiskUniverseError(
        f"Could not find manager_id={subaccount_state.manager_id} in "
        f"risk_universe_id={subaccount_state.risk_universe_id} for subaccount {subaccount_state.subaccount_id}."
    )


def filter_active_options(
    instruments: Iterable[Instrument],
    *,
    underlying: str,
    risk_universe_id: int | None = None,
    option_type: str = "ALL",
    min_dte_days: float = 0.0,
    max_dte_days: float = 365.0,
    now_sec: float | None = None,
    limit: int | None = None,
) -> list[Instrument]:
    """Filter active option instruments for an underlying, risk universe, side, and DTE range.

    Sorted by nearest expiry first, then strike ascending.
    """
    now = time.time() if now_sec is None else now_sec
    target_ccy = underlying.upper()
    target_side = option_type.upper()

    matched: list[tuple[int, Decimal, Instrument]] = []
    for inst in instruments:
        if inst.instrument_type != AssetType.option:
            continue
        if not inst.is_active:
            continue
        if inst.base_currency.upper() != target_ccy:
            continue
        if risk_universe_id is not None and inst.risk_universe_id != risk_universe_id:
            continue

        details = inst.option_details
        if details is UNSET or details is None:
            continue

        side = _margin_type_str(details.option_type).upper()
        if target_side != "ALL" and side != target_side:
            continue

        dte_days = (details.expiry - now) / 86400.0
        if dte_days < min_dte_days or dte_days > max_dte_days:
            continue

        matched.append((details.expiry, Decimal(str(details.strike)), inst))

    matched.sort(key=lambda item: (item[0], item[1]))
    selected = [item[2] for item in matched]
    if limit is not None and limit > 0:
        return selected[:limit]
    return selected


def resolve_option_manager_for_underlyings(
    universes: Sequence[RiskUniverse],
    *,
    underlyings: Sequence[str],
    collateral: str = "USDC",
    margin_type: str | None = None,
    require_margin_credit: bool = True,
) -> ResolvedManager:
    """Resolve a single non-fallback manager supporting ALL requested `<UNDERLYING>-OPTION` families."""
    families = [f"{u.upper()}-OPTION" for u in underlyings]
    target_collateral = collateral.upper()
    target_margin = margin_type.upper() if margin_type else None

    for universe in universes:
        if universe.risk_universe_id == FALLBACK_UNIVERSE_ID:
            continue
        u_name = _unwrap_str(universe.name, f"universe-{universe.risk_universe_id}")
        for manager in universe.managers:
            m_type = _margin_type_str(manager.margin_type)
            if target_margin and m_type.upper() != target_margin:
                continue
            if not all(fam in manager.instruments for fam in families):
                continue
            matched_col = next(
                (c for c in manager.collaterals if c.name.upper() == target_collateral),
                None,
            )
            if matched_col is None:
                continue
            if require_margin_credit and not _has_positive_margin_credit(matched_col):
                continue
            return ResolvedManager(
                risk_universe_id=universe.risk_universe_id,
                universe_name=u_name,
                manager_id=manager.manager_id,
                margin_type=m_type,
                instruments=tuple(manager.instruments),
                collateral=matched_col,
            )

    margin_hint = f" with margin_type={margin_type}" if margin_type else ""
    raise RiskUniverseError(
        f"No non-fallback manager found supporting {families} with collateral {target_collateral}{margin_hint}."
    )


def validate_subaccount_for_underlyings(
    subaccount_state: SubaccountState,
    universes: Sequence[RiskUniverse],
    *,
    underlyings: Sequence[str],
) -> ResolvedManager:
    """Verify an existing subaccount can trade all requested `<UNDERLYING>-OPTION` families."""
    resolved: ResolvedManager | None = None
    for u in underlyings:
        resolved = validate_subaccount_for_options(subaccount_state, universes, underlying=u)
    if resolved is None:
        raise RiskUniverseError("At least one underlying must be provided.")
    return resolved


def select_nearest_expiry_otm_options(
    instruments: Iterable[Instrument],
    *,
    underlying: str,
    spot_price: Decimal,
    risk_universe_id: int | None = None,
    min_dte_days: float = 0.0,
    max_dte_days: float = 1.0,
    strikes_per_side: int = 6,
    now_sec: float | None = None,
) -> list[Instrument]:
    """Select OTM calls and puts on the nearest active expiry (ideal for 0DTE strangles).

    Returns up to `strikes_per_side` OTM calls (strike >= spot) and `strikes_per_side` OTM puts
    (strike <= spot) closest to `spot_price` on the earliest matching expiry.
    """
    candidates = filter_active_options(
        instruments,
        underlying=underlying,
        risk_universe_id=risk_universe_id,
        option_type="ALL",
        min_dte_days=min_dte_days,
        max_dte_days=max_dte_days,
        now_sec=now_sec,
    )
    if not candidates:
        return []

    nearest_expiry = min(inst.option_details.expiry for inst in candidates)  # type: ignore[union-attr]
    same_expiry = [inst for inst in candidates if inst.option_details.expiry == nearest_expiry]  # type: ignore[union-attr]

    otm_calls = [
        inst
        for inst in same_expiry
        if _margin_type_str(inst.option_details.option_type).upper() == "C"  # type: ignore[union-attr]
        and Decimal(str(inst.option_details.strike)) >= spot_price  # type: ignore[union-attr]
    ]
    otm_puts = [
        inst
        for inst in same_expiry
        if _margin_type_str(inst.option_details.option_type).upper() == "P"  # type: ignore[union-attr]
        and Decimal(str(inst.option_details.strike)) <= spot_price  # type: ignore[union-attr]
    ]

    # Sort closest to spot first
    otm_calls.sort(key=lambda i: abs(Decimal(str(i.option_details.strike)) - spot_price))  # type: ignore[union-attr]
    otm_puts.sort(key=lambda i: abs(Decimal(str(i.option_details.strike)) - spot_price))  # type: ignore[union-attr]

    return otm_calls[:strikes_per_side] + otm_puts[:strikes_per_side]
