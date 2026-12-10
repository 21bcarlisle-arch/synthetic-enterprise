"""Company pricing layer — observable-data forward price model.

The company cannot see the SIM's forward_curve.py internals (parameters,
seasonal multipliers, risk_factor). It builds its own forward price estimate
from the same observable market data a real UK supplier could access:
published spot electricity prices (Elexon SSP) and gas prices (NBP/TTF proxy).

Base algorithm: rolling mean of daily means over the lookback window, plus a
fixed risk premium.

Phase 13d adds a seasonal adjustment for electricity (observable from
historical Elexon spot price patterns — any pricing team would know this):
- Winter delivery (Oct-Mar): +8% above the rolling mean (higher demand)
- Summer delivery (Apr-Sep): -4% below the rolling mean (lower demand)

Phase 13e adds gas-specific seasonal parameters (more pronounced than electricity).

Phase 14c adds an adaptive lookback window: when recent market volatility
(last 30 days) is high relative to the prior 90-day baseline, the lookback
window is shortened so the rolling mean reflects current-regime prices rather
than diluting them with stale pre-crisis data. This reduces the systematic
under-pricing error during the 2021-22 price spike (where a 120-day mean
included several months of pre-spike calm prices that anchored estimates too low).

Phase 17a adds a portfolio learning premium: the company observes its own
completed electricity term margin rates (actual margin / revenue) and adjusts
future tariffs upward when recent margins are below a target rate. This is a
slower-acting, portfolio-wide signal complementing Phase 16c's per-customer
emergency surcharge. Expected impact: sustained under-pricing in 2021-22
triggers a portfolio-wide premium lift that carries into 2023-24.
"""

import statistics
from bisect import bisect_left, bisect_right
from datetime import date, timedelta

COMPANY_LOOKBACK_DAYS = 120
# Phase 45c: elec 15%→8% (UK I&C competitive: 5-8% above NAP). Gas 20%→10%.
# Phase 46a: gas further 10%→5%. UK resi fixed gas: NBP + ~5% covers thin service margin.
# Pass-through gas already bills at spot + £2/MWh service fee (Phase 45b), so gas premium
# only affects fixed-term gas tariffs where company takes wholesale price risk.
COMPANY_RISK_PREMIUM_FRACTION = 0.08
GAS_RISK_PREMIUM_FRACTION = 0.05    # Phase 20a: gas higher basis risk; 45c: 20%→10%; 46a: 10%→5%
TERM_LENGTH_PREMIUM_PCT_PER_YEAR = 0.02  # Phase 48a: 2% per year beyond 12m (forward curve term structure)
MIN_RECORDS_FOR_ESTIMATE = 30

SEASONAL_UPLIFT_ENABLED = True
WINTER_MONTHS = frozenset({10, 11, 12, 1, 2, 3})

# Electricity seasonal parameters (Phase 13d)
WINTER_SEASONAL_UPLIFT = 0.08
SUMMER_SEASONAL_DISCOUNT = 0.04

# Gas seasonal parameters (Phase 13e): more pronounced than electricity
# UK NBP spot prices are structurally higher in winter (heating demand)
# and lower in summer (injection season). Real supplier pricing teams
# would apply a seasonal shape to NBP-based contract pricing.
GAS_WINTER_SEASONAL_UPLIFT = 0.15
GAS_SUMMER_SEASONAL_DISCOUNT = 0.08

# Adaptive lookback parameters (Phase 14c)
# Compare recent 30-day price std vs prior 90-day baseline std.
# High vol_ratio (recent more volatile) → shorten lookback to react to new regime.
# Low vol_ratio (recent calmer) → extend lookback up to max for smoother estimate.
ADAPTIVE_LOOKBACK_ENABLED = True
ADAPTIVE_VOL_RECENT_DAYS = 30       # recent window for volatility comparison
ADAPTIVE_VOL_BASELINE_DAYS = 90     # baseline window (ends RECENT_DAYS before delivery)
ADAPTIVE_LOOKBACK_MIN = 30          # floor (days)
ADAPTIVE_LOOKBACK_MAX = 180         # ceiling (days)
ADAPTIVE_VOL_MIN_BASELINE_STD = 0.5 # £/MWh; below this, vol ratio is undefined — keep base

# Phase 17a: Portfolio learning premium — adjust tariff based on recent margin outcomes
# NAMED SIMPLIFICATION, and a DORMANT one. No published source sets the margin a supplier should
# aim for; the cap's EBIT allowance (1.9%, then ~2.5%) is a comparator, not an aim
# (docs/domain_artefact_library/regulatory/price_cap_ebit_allowance.md). Since 2026-10-14 the
# premium's setpoint is what the lookback's own terms were priced to earn
# (`renewal_rate_chain._priced_for_target`); this 8% answers only when a term in the window does
# not state that, which happened on 0 of 589 premium readings in the book of 856758c1e9.
# To do it properly: when the aim is unstated, make no move, and delete this number.
PORTFOLIO_TARGET_MARGIN_RATE = 0.08
PORTFOLIO_PREMIUM_LOOKBACK = 4        # look at last N completed electricity terms (portfolio-wide)
PORTFOLIO_PREMIUM_HALF_LIFE = 0.50    # fraction of gap to close per pricing cycle (50%)
PORTFOLIO_PREMIUM_MIN = -0.05         # max tariff reduction if over-earning (5%)
PORTFOLIO_PREMIUM_MAX = 0.15          # max tariff surcharge if under-earning (15%)

# Phase 18a: Regime detection — compare short-term price trend vs longer baseline.
# If prices are in an upswing (short mean > long mean by THRESHOLD), apply a crisis premium
# to the forward estimate. If in a downswing, apply a discount.
# Complementary to Phase 14c (adaptive lookback handles volatility; this handles trend direction).
# Phase 49: EWMA base estimate — replaces simple rolling mean for faster regime adaptation.
# Half-life 30 days: price from 30d ago contributes 50% weight vs today's price.
# Strictly backward-looking (PIT safe); observable from Elexon SSP history.
EWMA_HALF_LIFE_DAYS = 30

# Phase 49: Dynamic term structure slope — contango/backwardation from observable spot data.
# Compare short-term EWMA (recent market) vs long-term EWMA (medium-term baseline).
# Positive slope = contango (rising market) → longer tenors price higher.
# Negative slope = backwardation (falling market) → longer tenors price lower.
TERM_SLOPE_SHORT_DAYS = 30
TERM_SLOPE_LONG_DAYS = 90
# Annualised slope caps: limit the slope impact even in extreme regimes.
TERM_SLOPE_CAP = 0.15     # max +15%/year (contango)
TERM_SLOPE_FLOOR = -0.08  # max -8%/year (backwardation — asymmetric: floored higher to protect margin)
TERM_SLOPE_MIN_RECORDS = 15

REGIME_DETECT_ENABLED = True
REGIME_SHORT_WINDOW = 60     # days for the "recent" regime mean
REGIME_LONG_WINDOW = 180     # days for the "baseline" regime mean
REGIME_UPWARD_THRESHOLD = 1.10   # short/long ratio above this → upward regime
REGIME_DOWNWARD_THRESHOLD = 0.90 # short/long ratio below this → downward regime
REGIME_PREMIUM_FACTOR = 0.50     # fraction of excess ratio to apply as premium
REGIME_PREMIUM_MAX = 0.15        # cap upward premium at +15%
REGIME_PREMIUM_MIN = -0.05       # cap downward discount at -5%
REGIME_MIN_RECORDS = 20          # minimum records in each window to compute ratio


class _DailyIndex:
    """One price-record list grouped by day, so a window is a bisection rather than a full scan.

    WHY (2026-10-21): every `get_forward_price` call walked the whole 168k-record SSP history
    seven times to read a window of a few hundred days -- 37M `date.fromisoformat` calls to price
    one household's 38 terms, 10.6 s of its 11.0 s schedule, and the bulk of the nightly census's
    simulation setups. The answer is unchanged: each day's mean is the same `statistics.mean`
    over the same floats in record order, computed once and kept.

    Built only for a list whose keys are canonical `YYYY-MM-DD` and already in order. Only then do
    chronological order, first-appearance order and string-sort order coincide. Any other list
    takes the original scan, so no input can get a different answer from this path.
    """

    __slots__ = ("records", "n", "first", "last", "dates", "keys", "prices", "cum", "_means")

    def __init__(self, records: list[dict]):
        self.records, self.n = records, len(records)
        self.first, self.last = records[0], records[-1]
        self.dates: list[date] = []
        self.keys: list[str] = []
        self.prices: list[list] = []
        for r in records:
            key = r["settlementDate"]
            if self.keys and key == self.keys[-1]:
                self.prices[-1].append(r["systemSellPrice"])
                continue
            if self.keys and key < self.keys[-1]:
                raise _NotIndexable
            d = date.fromisoformat(key)
            if d.isoformat() != key:
                raise _NotIndexable
            self.dates.append(d)
            self.keys.append(key)
            self.prices.append([r["systemSellPrice"]])
        self.cum = [0]
        for v in self.prices:
            self.cum.append(self.cum[-1] + len(v))
        self._means: dict[int, float] = {}

    def holds(self, records: list[dict]) -> bool:
        return (self.records is records and len(records) == self.n
                and records[0] is self.first and records[-1] is self.last)

    def span(self, start: date, end: date) -> tuple[int, int]:
        return bisect_left(self.dates, start), bisect_right(self.dates, end)

    def means(self, lo: int, hi: int) -> list[float]:
        out = []
        for i in range(lo, hi):
            m = self._means.get(i)
            if m is None:
                m = self._means[i] = statistics.mean(self.prices[i])
            out.append(m)
        return out


class _NotIndexable(Exception):
    pass


class _AggregateIndex(_DailyIndex):
    """A `_DailyIndex` rebuilt from per-day `(date, count, mean)` rows instead of half-hourly records.

    The forward reads only two things per day: the record count (the `MIN_RECORDS_FOR_ESTIMATE`
    floor, through `cum`) and the daily mean (EWMA, adaptive lookback, regime and slope, through
    `means`). Both are carried exactly, so the price is the same float as the half-hourly path's.
    """

    def __init__(self, rows: list[tuple[str, int, float]]):
        self.records, self.n, self.first, self.last = None, len(rows), None, None
        self.dates, self.keys, self.prices = [], [], []
        self.cum = [0]
        means = []
        for key, count, mean in rows:
            d = date.fromisoformat(key)
            if d.isoformat() != key or (self.dates and d <= self.dates[-1]) or count < 1:
                raise ValueError(f"daily feed row out of order, non-canonical or empty: {key!r}")
            self.dates.append(d)
            self.keys.append(key)
            self.cum.append(self.cum[-1] + count)
            means.append(mean)
        self._means = dict(enumerate(means))


class DailyPriceFeed:
    """A spot-price history held as one `(date, count, mean)` row per day, not one dict per period.

    WHY (2026-11-22): the campaign-time first-term quote needs the company's forward before the
    run has loaded its prices, and the half-hourly SSP history costs +238 MB resident (376 MB peak)
    to hold. About 3,500 rows strike the same forward. Accepted wherever `get_forward_price` takes
    `price_records`; the per-day mean is the same `statistics.mean` the index would compute.
    Holds only what the published history holds -- every read is still bounded by its window.
    """

    __slots__ = ("rows", "index")

    def __init__(self, rows: list[tuple[str, int, float]]):
        self.rows = [(str(k), int(c), float(m)) for k, c, m in rows]
        self.index = _AggregateIndex(self.rows)

    @classmethod
    def from_records(cls, price_records: list[dict]) -> "DailyPriceFeed":
        try:
            index = _DailyIndex(price_records)
        except _NotIndexable:
            raise ValueError("a daily feed needs canonical YYYY-MM-DD keys in date order") from None
        return cls([(k, len(v), statistics.mean(v)) for k, v in zip(index.keys, index.prices)])

    def __len__(self) -> int:
        return self.index.cum[-1]


#: Keyed on the list's identity; the entry holds the list, so the id cannot be reused while it is
#: cached. Bounded because tests build many short-lived lists.
_INDEXES: dict[int, _DailyIndex | None] = {}
_INDEX_CAP = 8


def _daily_index(price_records: list[dict]) -> _DailyIndex | None:
    if isinstance(price_records, DailyPriceFeed):
        return price_records.index
    if not price_records:
        return None
    entry = _INDEXES.get(id(price_records))
    if isinstance(entry, _DailyIndex) and entry.holds(price_records):
        return entry
    try:
        entry = _DailyIndex(price_records)
    except _NotIndexable:
        return None
    if len(_INDEXES) >= _INDEX_CAP:
        _INDEXES.pop(next(iter(_INDEXES)))
    _INDEXES[id(price_records)] = entry
    return entry


def _scan_daily_means_for_window(
    price_records: list[dict],
    window_start: date,
    window_end: date,
) -> list[float]:
    daily: dict[str, list[float]] = {}
    for r in price_records:
        d = date.fromisoformat(r["settlementDate"])
        if window_start <= d <= window_end:
            daily.setdefault(r["settlementDate"], []).append(r["systemSellPrice"])
    return [statistics.mean(v) for v in daily.values()]


def _daily_means_for_window(
    price_records: list[dict],
    window_start: date,
    window_end: date,
) -> list[float]:
    index = _daily_index(price_records)
    if index is None:
        return _scan_daily_means_for_window(price_records, window_start, window_end)
    return index.means(*index.span(window_start, window_end))


def _compute_ewma(daily_means: list[float], half_life_days: int = EWMA_HALF_LIFE_DAYS) -> float:
    """Exponentially weighted mean of daily means (chronological order, oldest first).

    alpha = 1 - 0.5^(1/half_life): a price from half_life_days ago contributes
    50% of the weight of today's price. Faster regime adaptation than simple mean.
    """
    if not daily_means:
        return 0.0
    alpha = 1.0 - 0.5 ** (1.0 / half_life_days)
    ewma = daily_means[0]
    for v in daily_means[1:]:
        ewma = alpha * v + (1.0 - alpha) * ewma
    return ewma


def _estimate_term_structure_slope(
    delivery_date: str,
    price_records: list[dict],
) -> float:
    """Estimate annualised contango/backwardation slope from observable spot data.

    Compares short-term EWMA (TERM_SLOPE_SHORT_DAYS) with long-term EWMA
    (TERM_SLOPE_LONG_DAYS). The ratio, annualised over the gap between the two
    windows, gives the implied slope of the forward curve.

    A real pricing team would observe that if spot has risen 10% over the past
    60 days, the forward curve is in contango and longer-dated contracts should
    be priced higher to reflect the market's implied direction.

    Returns annualised slope fraction capped to [TERM_SLOPE_FLOOR, TERM_SLOPE_CAP].
    Returns 0.0 when insufficient data.
    """
    end_date = date.fromisoformat(delivery_date) - timedelta(days=1)
    short_start = end_date - timedelta(days=TERM_SLOPE_SHORT_DAYS - 1)
    long_start = end_date - timedelta(days=TERM_SLOPE_LONG_DAYS - 1)
    long_end = short_start - timedelta(days=1)

    def _chronological_means(window_start: date, window_end: date) -> list[float]:
        index = _daily_index(price_records)
        if index is not None:
            return index.means(*index.span(window_start, window_end))
        daily: dict[str, list[float]] = {}
        for r in price_records:
            d = date.fromisoformat(r["settlementDate"])
            if window_start <= d <= window_end:
                daily.setdefault(r["settlementDate"], []).append(r["systemSellPrice"])
        return [statistics.mean(v) for v in dict(sorted(daily.items())).values()]

    short_means = _chronological_means(short_start, end_date)
    long_means = _chronological_means(long_start, long_end)

    if len(short_means) < TERM_SLOPE_MIN_RECORDS or len(long_means) < TERM_SLOPE_MIN_RECORDS:
        return 0.0

    short_ewma = _compute_ewma(short_means)
    long_ewma = _compute_ewma(long_means)

    if long_ewma <= 0:
        return 0.0

    # Price change from long-term to short-term window, annualised over the gap
    gap_years = (TERM_SLOPE_LONG_DAYS - TERM_SLOPE_SHORT_DAYS) / 365.0
    raw_slope = (short_ewma - long_ewma) / long_ewma / gap_years

    return max(TERM_SLOPE_FLOOR, min(TERM_SLOPE_CAP, raw_slope))


def _compute_adaptive_lookback(
    delivery_date: str,
    price_records: list[dict],
    base_lookback: int,
) -> int:
    """Return an adaptive lookback window length based on recent vs baseline volatility.

    Compares the price std over the last ADAPTIVE_VOL_RECENT_DAYS with the std
    over the prior ADAPTIVE_VOL_BASELINE_DAYS. If recent vol is elevated (ratio > 1),
    shorten the lookback so the mean tracks the new market regime; if recent vol is
    subdued (ratio < 1), extend toward ADAPTIVE_LOOKBACK_MAX for a smoother estimate.

    Falls back to base_lookback when there are insufficient records for either window
    or when the baseline std is near zero (stable pre-data-history period).
    """
    end_date = date.fromisoformat(delivery_date) - timedelta(days=1)
    recent_start = end_date - timedelta(days=ADAPTIVE_VOL_RECENT_DAYS - 1)
    baseline_start = recent_start - timedelta(days=ADAPTIVE_VOL_BASELINE_DAYS)
    baseline_end = recent_start - timedelta(days=1)

    recent_means = _daily_means_for_window(price_records, recent_start, end_date)
    baseline_means = _daily_means_for_window(price_records, baseline_start, baseline_end)

    if len(recent_means) < 5 or len(baseline_means) < 20:
        return base_lookback

    recent_std = statistics.stdev(recent_means) if len(recent_means) > 1 else 0.0
    baseline_std = statistics.stdev(baseline_means) if len(baseline_means) > 1 else 0.0

    if baseline_std < ADAPTIVE_VOL_MIN_BASELINE_STD:
        return base_lookback

    vol_ratio = recent_std / baseline_std
    adaptive = int(base_lookback / max(0.1, vol_ratio))
    return max(ADAPTIVE_LOOKBACK_MIN, min(ADAPTIVE_LOOKBACK_MAX, adaptive))


def _compute_regime_premium(
    delivery_date: str,
    price_records: list[dict],
) -> float:
    """Compute a regime premium from the short-term vs long-term price trend.

    If spot prices have been trending upward (short mean > long mean × THRESHOLD),
    the company charges a premium above its baseline estimate to compensate for
    the likelihood of continued price rises. Downward trend yields a small discount.

    Returns a premium fraction in [REGIME_PREMIUM_MIN, REGIME_PREMIUM_MAX].
    Returns 0.0 if there are insufficient records in either window.
    """
    if not REGIME_DETECT_ENABLED:
        return 0.0
    end_date = date.fromisoformat(delivery_date) - timedelta(days=1)
    short_start = end_date - timedelta(days=REGIME_SHORT_WINDOW - 1)
    long_start = end_date - timedelta(days=REGIME_LONG_WINDOW - 1)

    short_means = _daily_means_for_window(price_records, short_start, end_date)
    long_means = _daily_means_for_window(price_records, long_start, end_date)

    if len(short_means) < REGIME_MIN_RECORDS or len(long_means) < REGIME_MIN_RECORDS:
        return 0.0
    if (long_mean := statistics.mean(long_means)) <= 0:
        return 0.0

    ratio = statistics.mean(short_means) / long_mean

    if ratio >= REGIME_UPWARD_THRESHOLD:
        excess = ratio - REGIME_UPWARD_THRESHOLD
        return min(REGIME_PREMIUM_MAX, excess * REGIME_PREMIUM_FACTOR)
    if ratio <= REGIME_DOWNWARD_THRESHOLD:
        deficit = REGIME_DOWNWARD_THRESHOLD - ratio
        return max(REGIME_PREMIUM_MIN, -deficit * REGIME_PREMIUM_FACTOR)
    return 0.0


class CompanyTariffEngine:
    """Company-observable forward price estimator.

    Reads only publicly available spot price records (same format as
    sim.system_prices_history: {'settlementDate': 'YYYY-MM-DD',
    'systemSellPrice': float}) — never imports sim/forward_curve.py.
    """

    def get_forward_price(
        self,
        fuel: str,
        as_of: str,
        price_records: list[dict],
        lookback_days: int = COMPANY_LOOKBACK_DAYS,
        risk_premium: float | None = None,
        seasonal: bool = SEASONAL_UPLIFT_ENABLED,
        adaptive_lookback: bool = ADAPTIVE_LOOKBACK_ENABLED,
        regime_detect: bool = REGIME_DETECT_ENABLED,
        term_months: int = 12,
    ) -> float:
        """Estimate forward price from observable spot history.

        fuel: 'electricity' or 'gas' (seasonal adjustment applies to both).
        as_of: ISO date the estimate is made on. It is the INFORMATION CUTOFF: only records BEFORE
            it are read. It was named `delivery_date` until 10 Dec 2026, and a caller passing a real
            future delivery start would have read the spot between its decision and that start.
            Pass the decision day, never the delivery day.
        price_records: list of {'settlementDate': str, 'systemSellPrice': float}.
        lookback_days: base days back from as_of to look (default 120).
            Overridden by adaptive_lookback when enabled.
        risk_premium: fraction above EWMA base to charge. Defaults to
            GAS_RISK_PREMIUM_FRACTION for gas, COMPANY_RISK_PREMIUM_FRACTION
            for electricity.
        seasonal: apply winter/summer adjustment (default True).
        adaptive_lookback: adjust lookback window based on recent vs baseline
            volatility (Phase 14c). Pass False for deterministic tests.
        regime_detect: apply regime premium when short-term price trend diverges
            from long-term baseline (Phase 18a). Pass False for deterministic tests.

        Returns: forward price estimate in £/MWh.

        Raises ValueError if no records found in lookback window and no
        fallback window is available (caller should handle bootstrap cases).
        """
        if risk_premium is None:
            risk_premium = GAS_RISK_PREMIUM_FRACTION if fuel == "gas" else COMPANY_RISK_PREMIUM_FRACTION
        if adaptive_lookback:
            lookback_days = _compute_adaptive_lookback(as_of, price_records, lookback_days)

        start_date = date.fromisoformat(as_of)
        end_lookback = start_date - timedelta(days=1)
        start_lookback = start_date - timedelta(days=lookback_days)

        index = _daily_index(price_records)
        if index is not None:
            lo, hi = index.span(start_lookback, end_lookback)
            found = index.cum[hi] - index.cum[lo]
        else:
            filtered = [
                r for r in price_records
                if start_lookback <= date.fromisoformat(r["settlementDate"]) <= end_lookback
            ]
            found = len(filtered)

        if found < MIN_RECORDS_FOR_ESTIMATE:
            raise ValueError(
                f"Insufficient price records for company estimate at {as_of}: "
                f"found {found}, need at least {MIN_RECORDS_FOR_ESTIMATE}"
            )

        if index is not None:
            daily_means = index.means(lo, hi)
        else:
            daily: dict[str, list[float]] = {}
            for r in filtered:
                daily.setdefault(r["settlementDate"], []).append(r["systemSellPrice"])
            # Phase 49: sort chronologically so EWMA weights recent prices higher.
            daily_means = [statistics.mean(v) for v in dict(sorted(daily.items())).values()]

        # Phase 49: EWMA base (replaces simple mean) — faster regime adaptation.
        base = _compute_ewma(daily_means)

        if seasonal:
            delivery_month = start_date.month
            is_winter = delivery_month in WINTER_MONTHS
            if fuel == "electricity":
                base *= (1.0 + WINTER_SEASONAL_UPLIFT) if is_winter else (1.0 - SUMMER_SEASONAL_DISCOUNT)
            elif fuel == "gas":
                base *= (1.0 + GAS_WINTER_SEASONAL_UPLIFT) if is_winter else (1.0 - GAS_SUMMER_SEASONAL_DISCOUNT)

        # Phase 18a: apply regime premium before final risk premium
        if regime_detect:
            regime_prem = _compute_regime_premium(as_of, price_records)
            base *= (1.0 + regime_prem)

        # Phase 48a: structural term-length premium — longer contracts command higher margin.
        # A 2-year deal exposes the company to 2 years of price risk; CAL+2 trades above CAL+1.
        structural_term_premium = max(0.0, (term_months / 12.0) - 1.0) * TERM_LENGTH_PREMIUM_PCT_PER_YEAR

        # Phase 49: dynamic term structure slope — contango adds premium per tenor year,
        # backwardation reduces it. Observed from short vs long EWMA of spot prices.
        slope = _estimate_term_structure_slope(as_of, price_records)
        tenor_years = term_months / 12.0
        dynamic_slope_premium = slope * tenor_years

        return base * (1.0 + risk_premium + structural_term_premium + dynamic_slope_premium)


def compute_portfolio_premium(
    recent_margin_rates: list[float],
    target: float = PORTFOLIO_TARGET_MARGIN_RATE,
    half_life: float = PORTFOLIO_PREMIUM_HALF_LIFE,
    premium_min: float = PORTFOLIO_PREMIUM_MIN,
    premium_max: float = PORTFOLIO_PREMIUM_MAX,
) -> float:
    """Compute a tariff adjustment premium from recent portfolio-wide electricity margin rates.

    recent_margin_rates: list of (actual_margin / revenue) floats from completed electricity
        terms across all customers. The company observes these from its own P&L — no SIM
        internals required.

    Returns a premium fraction to multiply onto unit_rate: positive = surcharge,
    negative = discount, clamped to [premium_min, premium_max].

    If no history is available (first N terms), returns 0.0 (no adjustment).
    """
    if not recent_margin_rates:
        return 0.0
    mean_margin = statistics.mean(recent_margin_rates)
    shortfall = target - mean_margin   # positive when below target → raise rates
    raw_premium = shortfall * half_life
    return max(premium_min, min(premium_max, raw_premium))
