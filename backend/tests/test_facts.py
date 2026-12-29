from decimal import Decimal

from app.services.facts import compute_facts

MONTHLY = [
    {"month": "2026-06", "revenue": Decimal("700900")},
    {"month": "2026-07", "revenue": Decimal("780000")},
    {"month": "2026-08", "revenue": Decimal("690000")},
    {"month": "2026-09", "revenue": Decimal("490000")},
    {"month": "2026-10", "revenue": Decimal("952400")},
    {"month": "2026-11", "revenue": Decimal("1021900")},
    {"month": "2026-12", "revenue": Decimal("282600")},
]


def test_largest_rise_is_computed_not_guessed():
    text = " ".join(compute_facts(MONTHLY))
    # the biggest rise is Sep -> Oct, not Oct -> Nov
    assert "Largest rise between consecutive periods: 2026-09 to 2026-10, +462,400" in text


def test_largest_drop_and_extremes():
    text = " ".join(compute_facts(MONTHLY))
    assert "Largest drop between consecutive periods: 2026-11 to 2026-12, -739,300" in text
    assert "Highest period: 2026-11 with 1,021,900" in text
    assert "Lowest period: 2026-12 with 282,600" in text


def test_unsorted_time_rows_are_sorted():
    shuffled = list(reversed(MONTHLY))
    assert compute_facts(shuffled) == compute_facts(MONTHLY)


def test_ranking_rows():
    rows = [
        {"customer": "A", "total": 900},
        {"customer": "B", "total": 700},
        {"customer": "C", "total": 100},
    ]
    facts = compute_facts(rows)
    assert "Highest: A with 900." in facts
    assert "Gap between the top two: 200." in facts
    assert not any("rise" in f for f in facts)


def test_unsuitable_shapes_return_nothing():
    assert compute_facts([]) == []
    assert compute_facts([{"product": "x", "revenue": 5}]) == []
    assert compute_facts([{"a": "x"}, {"a": "y"}]) == []