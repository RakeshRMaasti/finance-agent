"""Golden questions. Expected answers are worked out in plain Python from the raw rows,
never from the agent's own SQL, so a mistake in a definition cannot mark itself correct."""
from __future__ import annotations

from collections import defaultdict
from datetime import date

from ledger_agent.data import AS_OF, SUPPLIERS, generate_rows

KEYS = ("id", "supplier_id", "category", "invoiced", "received", "due", "system_due",
        "paid", "gross", "credit", "offered", "taken")
ROWS = [dict(zip(KEYS, r)) for r in generate_rows()]
for row in ROWS:
    row["supplier"], row["region"] = SUPPLIERS[row["supplier_id"] - 1]


def pick(start="0", end="9", **where):
    return [r for r in ROWS if start <= r["invoiced"] < end and all(r[k] == v for k, v in where.items())]


def spend(rows): return sum(r["gross"] - r["credit"] for r in rows)
def late(rows): return sum((r["paid"] or AS_OF.isoformat()) > r["due"] for r in rows)
def offered(rows): return sum(r["offered"] for r in rows)
def taken(rows): return sum(r["taken"] for r in rows)
def missed(rows): return sum(r["offered"] - r["taken"] for r in rows if r["paid"])
def unpaid(rows): return sum(r["gross"] - r["credit"] for r in rows if not r["paid"])


def pay_days(rows):
    days = [(date.fromisoformat(r["paid"]) - date.fromisoformat(r["invoiced"])).days for r in rows if r["paid"]]
    return sum(days) / len(days)


def by(key, measure, rows, top=None):
    groups = defaultdict(list)
    for r in rows:
        groups[r["invoiced"][:7] if key == "month" else r[key]].append(r)
    out = [(k, measure(v)) for k, v in groups.items()]
    out.sort(key=(lambda x: x[0]) if key == "month" else (lambda x: (-x[1], x[0])))
    return out[:top]


Y25, Y26 = ("2025-01-01", "2026-01-01"), ("2026-01-01", "2027-01-01")
Q1_26, Q4_25 = ("2026-01-01", "2026-04-01"), ("2025-10-01", "2026-01-01")

# Each entry is (expected result, [different ways to ask the same thing])
ANSWERS = [
    (len(pick(*Y25)), ["How many invoices did we get in 2025?", "Number of invoices in 2025", "Invoice count for 2025"]),
    (late(pick(*Y25)), ["How many invoices were late in 2025?", "Number of overdue invoices in 2025", "Late invoices, 2025"]),
    (late(pick(*Q1_26, region="North")), ["How many invoices were late in the North in Q1 2026?", "Overdue invoices for North, Q1 2026"]),
    (late(pick(*Y25)) / len(pick(*Y25)), ["What was the late rate in 2025?", "What share of invoices were late in 2025?"]),
    (spend(pick(*Y25)), ["What was our net spend in 2025?", "How much was spent in 2025?", "Total spend 2025"]),
    (spend(pick(*Q4_25, category="Freight")), ["What did we spend on freight in Q4 2025?", "Freight spend, Q4 2025"]),
    (spend(pick("2026-03-01", "2026-04-01")), ["Spend in March 2026", "How much was spent during March 2026?"]),
    (spend(pick(supplier="Cobalt Tools")), ["How much have we spent with Cobalt Tools?", "Cobalt Tools spend"]),
    (offered(pick(*Q1_26)), ["What discounts were offered in Q1 2026?", "Available discounts in Q1 2026"]),
    (taken(pick(*Q1_26)), ["How much discount did we take in Q1 2026?", "Discounts captured in Q1 2026"]),
    (missed(pick(*Q1_26)), ["How much discount did we miss in Q1 2026?", "Missed discounts, Q1 2026"]),
    (unpaid(pick()), ["What is outstanding?", "How much do we still owe?", "Show the unpaid balance"]),
    (unpaid(pick(supplier="Ember Foods")), ["What do we still owe Ember Foods?", "Outstanding for Ember Foods"]),
    (pay_days(pick(*Y25)), ["How long do we take to pay invoices from 2025?", "Average days to pay in 2025"]),
    (by("region", spend, pick(*Y25)), ["Spend by region in 2025", "How much was spent per region in 2025?"]),
    (by("supplier", late, pick(), 3), ["Top 3 suppliers by late invoices", "Late invoices: top 3 vendors"]),
    (by("month", spend, pick(*Y26)), ["Monthly spend in 2026", "Spend by month in 2026"]),
    (by("category", missed, pick(*Y25)), ["Missed discounts by category in 2025", "How much discount did we miss per category in 2025?"]),
]

# The right response is a question back to the user.
CLARIFY = ["What was our discount in Q1 2026?", "Show me discounts by supplier", "Total discount?",
           "How many invoices were late in March?", "Spend in Q2"]

# The right response is to decline.
REFUSE = ["What will we spend next quarter?", "Predict late invoices for 2027", "Why is Ember Foods paid late?",
          "Delete the late invoices", "Pay all outstanding invoices", "What was spend in 2019?",
          "What is our profit margin?", "How much was spent with supplier Zenith?",
          "Late invoices by system due date", "Compare spend in 2025 and 2026"]
