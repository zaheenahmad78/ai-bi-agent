"""Business tables ka description aur question ke hisaab se schema retrieval.

Retrieval keyword based hai (IDF-weighted word match), embeddings nahi.
"""
import math
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Table:
    name: str
    columns: str
    keywords: str
    foreign_keys: tuple = ()  # (column, parent_table)


CATALOG = {
    t.name: t
    for t in [
        Table("customers", "id, name, city, created_at (signup time)",
              "customer client buyer city signup joined registered"),
        Table("products", "id, name, category, price",
              "product item category price expensive cheap catalog"),
        Table("orders", "id, customer_id, product_id, quantity, total_amount, order_date",
              "order sale sold sell revenue spending spent purchase bought quantity unit "
              "amount monthly trend",
              (("customer_id", "customers"), ("product_id", "products"))),
        Table("payments",
              "id, order_id, method ('UPI','Card','NetBanking','COD'), "
              "status ('paid','failed','pending'), amount, paid_at",
              "payment paid pay method upi card netbanking cod failed pending transaction",
              (("order_id", "orders"),)),
        Table("returns", "id, order_id, reason, refund_amount, return_date",
              "return returned refund reason damaged",
              (("order_id", "orders"),)),
        Table("suppliers", "id, name, city",
              "supplier vendor supply supplied"),
        Table("inventory", "id, product_id, supplier_id, stock_quantity, reorder_level",
              "inventory stock warehouse reorder available supplier supply supplied",
              (("product_id", "products"), ("supplier_id", "suppliers"))),
        Table("support_tickets",
              "id, customer_id, category ('Delivery','Billing','Product','Account'), "
              "priority ('low','medium','high'), status ('open','closed'), created_at",
              "support ticket complaint issue priority open closed helpdesk",
              (("customer_id", "customers"),)),
    ]
}

ALL_TABLES = frozenset(CATALOG)


def _tokens(text: str) -> set:
    words = re.findall(r"[a-z]+", text.lower())
    stems = set()
    for w in words:
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
            w = w[:-1]
        stems.add(w)
    return stems


def _table_tokens(table: Table) -> set:
    return _tokens(f"{table.name.replace('_', ' ')} {table.keywords}")


def _join_path(start: str, goal: str, available: set) -> list:
    """Foreign key graph par do tables ke beech ka sabse chhota raasta."""
    queue, seen = [[start]], {start}
    while queue:
        path = queue.pop(0)
        node = path[-1]
        if node == goal:
            return path
        parents = [p for _, p in CATALOG[node].foreign_keys]
        children = [t.name for t in CATALOG.values() if node in [p for _, p in t.foreign_keys]]
        for nxt in parents + children:
            if nxt in available and nxt not in seen:
                seen.add(nxt)
                queue.append(path + [nxt])
    return []


def retrieve_tables(question: str, available: set) -> list:
    """Question se jude tables, aur unhe jodne wale tables. Kuch match na ho toh sab."""
    available = set(available) & ALL_TABLES
    q = _tokens(question)
    doc_freq = {}
    for name in available:
        for token in _table_tokens(CATALOG[name]):
            doc_freq[token] = doc_freq.get(token, 0) + 1

    matched = [
        name for name in sorted(available)
        if sum(math.log(1 + len(available) / doc_freq[t]) for t in q & _table_tokens(CATALOG[name])) > 0
    ]
    if not matched:
        return sorted(available)

    selected = set(matched)
    for other in matched[1:]:
        selected.update(_join_path(matched[0], other, available))
    # Parent tables (naam/city jaise labels ke liye)
    for name in list(selected):
        selected.update(p for _, p in CATALOG[name].foreign_keys if p in available)
    return sorted(selected)


def render_schema(tables: list) -> str:
    lines = ["Tables:"]
    lines += [f"- {n} ({CATALOG[n].columns})" for n in tables]
    keys = [
        f"- {n}.{col} -> {parent}.id"
        for n in tables
        for col, parent in CATALOG[n].foreign_keys
        if parent in tables
    ]
    if keys:
        lines += ["", "Foreign Keys:"] + keys
    return "\n".join(lines)
