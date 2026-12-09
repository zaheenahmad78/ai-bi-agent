"""Execution accuracy: generated SQL ka result gold SQL ke result se milta hai ya nahi.
Column ke naam maayne nahi rakhte, sirf (label, value) pairs."""
from collections import Counter
from datetime import date, datetime
from decimal import Decimal

MONTH_FORMATS = ("%Y-%m", "%Y-%m-%d", "%b %Y", "%B %Y", "%Y-%b", "%m-%Y")


def _normalize(value):
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float, Decimal)):
        return round(float(value), 2)
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m")
    text = str(value).strip()
    for fmt in MONTH_FORMATS:
        try:
            return datetime.strptime(text[:10] if fmt == "%Y-%m-%d" else text, fmt).strftime("%Y-%m")
        except ValueError:
            continue
    return text.lower()


def same_result(expected: list, actual: list, values_only: bool = False) -> bool:
    def rows(data):
        out = []
        for row in data:
            values = [_normalize(v) for v in row.values()]
            out.append(tuple(values[1:] if values_only else values))
        return Counter(out)

    return rows(expected) == rows(actual)
