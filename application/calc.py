"""Everyday numbers for apps: money, percentages, averages and chart data.

Money (Decimal, rounded half-up like a till, never float surprises)
    round_money(2.675)                   Decimal("2.68")
    add_tax(100, 0.21)                   Decimal("121.00")      remove_tax(121, 0.21)  Decimal("100.00")
    split_evenly(100, 3)                 [33.34, 33.33, 33.33]  always adds up to the total

Percentages (fractions, ready for the |percent filter)
    share(25, 200)                       0.125
    percent_change(80, 100)              0.25                   None when there's nothing to compare to
    safe_div(10, 0)                      0

Lists of numbers (None values are skipped)
    average([4, None, 6])                5.0                    median([3, 1, 2])  2
    weighted_average([90, 70], [3, 1])   85.0
    clamp(120, 0, 100)                   100
    scale([10, 20, 30])                  [0.0, 0.5, 1.0]        rescale to 0..1 (or any range)

Chart data (a list, or a {label: value} dict like per_day() returns)
    moving_average(per_day(Order), 7)    smooth out a noisy series
    cumulative(per_month(User))          running total: users over time
"""
from decimal import ROUND_HALF_UP, Decimal


def _d(value):
    return value if isinstance(value, Decimal) else Decimal(str(value or 0))


def _clean(values):
    return [v for v in values if v is not None]


# ------------------------------------------------------------------ money
def round_money(amount, places=2):
    return _d(amount).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def add_tax(net, rate, places=2):
    """Net -> gross. rate is a fraction: 0.21 for 21%."""
    return round_money(_d(net) * (1 + _d(rate)), places)


def remove_tax(gross, rate, places=2):
    """Gross -> net."""
    return round_money(_d(gross) / (1 + _d(rate)), places)


def split_evenly(total, parts, places=2):
    """Split an amount into `parts` that add up exactly; the leftover cents go to the first parts."""
    if parts < 1:
        raise ValueError("parts must be at least 1")
    unit = Decimal(1).scaleb(-places)
    total = round_money(total, places)
    base = (total / parts).quantize(unit, rounding="ROUND_DOWN")
    extra = int((total - base * parts) / unit)
    return [base + unit if i < extra else base for i in range(parts)]


# ------------------------------------------------------------ percentages
def safe_div(a, b, default=0):
    try:
        return a / b if b else default
    except (TypeError, ZeroDivisionError):
        return default


def share(part, whole):
    """How much of the whole: 25 of 200 -> 0.125."""
    return safe_div(part, whole, 0.0)


def percent_change(old, new):
    """80 -> 100 is +0.25; 100 -> 80 is -0.2. None when old is 0 or missing."""
    if not old:
        return None
    return (new - old) / abs(old)


# --------------------------------------------------------- lists of numbers
def average(values):
    values = _clean(values)
    return sum(values) / len(values) if values else None


def median(values):
    values = sorted(_clean(values))
    if not values:
        return None
    mid = len(values) // 2
    return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2


def weighted_average(values, weights):
    pairs = [(v, w) for v, w in zip(values, weights) if v is not None and w]
    total = sum(w for _, w in pairs)
    return sum(v * w for v, w in pairs) / total if total else None


def clamp(value, low, high):
    return max(low, min(high, value))


def scale(values, low=0.0, high=1.0):
    """Rescale numbers so the smallest becomes `low` and the biggest `high`."""
    clean = _clean(values)
    if not clean:
        return list(values)
    lo, hi = min(clean), max(clean)
    span = hi - lo
    return [None if v is None else (low + (v - lo) * (high - low) / span if span else (low + high) / 2)
            for v in values]


# ------------------------------------------------------------- chart data
def _series(data):
    if isinstance(data, dict):
        return list(data.keys()), list(data.values())
    return None, list(data)


def _rebuild(keys, values):
    return dict(zip(keys, values)) if keys is not None else values


def moving_average(data, window=7):
    """Average of each point and the ones before it (up to `window` in total)."""
    keys, values = _series(data)
    out = []
    for i in range(len(values)):
        chunk = _clean(values[max(0, i - window + 1): i + 1])
        out.append(round(sum(chunk) / len(chunk), 2) if chunk else None)
    return _rebuild(keys, out)


def cumulative(data):
    """Running total, e.g. sign-ups per month -> users over time."""
    keys, values = _series(data)
    total, out = 0, []
    for v in values:
        total += v or 0
        out.append(total)
    return _rebuild(keys, out)
