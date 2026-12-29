"""Exact numbers for the insight step.

LLMs make arithmetic mistakes (wrong "largest rise", wrong differences).
So the numbers are computed here in plain Python and given to the model as
facts. The model only has to put them into words.
"""
import re
from datetime import date, datetime
from decimal import Decimal

_TIME_LABEL = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")


def _is_number(v) -> bool:
    return isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)


def _is_time(v) -> bool:
    if isinstance(v, (date, datetime)):
        return True
    return isinstance(v, str) and bool(_TIME_LABEL.match(v))


def _fmt(n) -> str:
    n = float(n)
    return f"{n:,.0f}" if abs(n) >= 100 else f"{n:,.2f}"


def _pct(change: float, base: float):
    return None if base == 0 else change / base * 100


def compute_facts(rows: list) -> list:
    """Return a list of plain-English fact strings computed from the rows.

    Works on the first non-numeric column (label) and the last numeric
    column (value). Returns [] when the shape is not suitable.
    """
    if not rows or len(rows) < 2:
        return []

    columns = list(rows[0].keys())
    value_col = next((c for c in reversed(columns) if _is_number(rows[0][c])), None)
    if value_col is None:
        return []
    label_col = next((c for c in columns if c != value_col), None)
    if label_col is None:
        return []

    pairs = [(r[label_col], float(r[value_col])) for r in rows if r.get(value_col) is not None]
    if len(pairs) < 2:
        return []

    facts = []
    is_time = all(_is_time(label) for label, _ in pairs)

    if is_time:
        pairs.sort(key=lambda p: str(p[0]))
        facts.append(f"Number of periods shown: {len(pairs)} ({pairs[0][0]} to {pairs[-1][0]}).")
        hi = max(pairs, key=lambda p: p[1])
        lo = min(pairs, key=lambda p: p[1])
        facts.append(f"Highest period: {hi[0]} with {_fmt(hi[1])}.")
        facts.append(f"Lowest period: {lo[0]} with {_fmt(lo[1])}.")

        steps = [
            (pairs[i - 1][0], pairs[i][0], pairs[i][1] - pairs[i - 1][1], pairs[i - 1][1])
            for i in range(1, len(pairs))
        ]
        rise = max(steps, key=lambda s: s[2])
        drop = min(steps, key=lambda s: s[2])
        if rise[2] > 0:
            p = _pct(rise[2], rise[3])
            extra = f" ({p:+.0f}%)" if p is not None else ""
            facts.append(f"Largest rise between consecutive periods: {rise[0]} to {rise[1]}, +{_fmt(rise[2])}{extra}.")
        if drop[2] < 0:
            p = _pct(drop[2], drop[3])
            extra = f" ({p:+.0f}%)" if p is not None else ""
            facts.append(f"Largest drop between consecutive periods: {drop[0]} to {drop[1]}, -{_fmt(-drop[2])}{extra}.")

        first, last = pairs[0], pairs[-1]
        change = last[1] - first[1]
        sign = "+" if change >= 0 else "-"
        facts.append(
            f"From the first period ({first[0]}, {_fmt(first[1])}) to the last ({last[0]}, {_fmt(last[1])}): "
            f"{sign}{_fmt(abs(change))}."
        )
    else:
        ranked = sorted(pairs, key=lambda p: p[1], reverse=True)
        top, second = ranked[0], ranked[1]
        facts.append(f"Highest: {top[0]} with {_fmt(top[1])}.")
        facts.append(f"Second highest: {second[0]} with {_fmt(second[1])}.")
        facts.append(f"Gap between the top two: {_fmt(top[1] - second[1])}.")
        bottom = ranked[-1]
        if len(ranked) > 2:
            facts.append(f"Lowest of the rows shown: {bottom[0]} with {_fmt(bottom[1])}.")

    return facts