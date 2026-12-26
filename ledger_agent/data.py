"""Made-up supplier invoices. The same seed always gives the same data.

The table is awkward on purpose. It has two due dates and two discount columns,
because that is what makes finance questions go quietly wrong in real systems.
"""
from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta

AS_OF = date(2026, 6, 30)

SUPPLIERS = [
    ("Alder Packaging", "North"), ("Birch Logistics", "South"), ("Cobalt Tools", "West"),
    ("Dune Textiles", "East"), ("Ember Foods", "North"), ("Fjord Chemicals", "West"),
    ("Grove Paper", "South"), ("Harbor Freight Lines", "East"), ("Iris Electronics", "West"),
    ("Juniper Services", "North"),
]
CATEGORIES = ["Materials", "Freight", "Services", "Equipment"]

SCHEMA = """
CREATE TABLE suppliers (supplier_id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE invoices (
  invoice_id INTEGER PRIMARY KEY,
  supplier_id INTEGER REFERENCES suppliers(supplier_id),
  category TEXT,
  invoice_date TEXT,
  received_date TEXT,
  contract_due_date TEXT,  -- invoice date + agreed terms
  system_due_date TEXT,    -- received date + default 45 days, set by the ledger
  paid_date TEXT,          -- empty when unpaid
  gross_amount REAL,
  credit_note REAL,
  discount_offered REAL,
  discount_taken REAL
);
"""


def generate_rows(seed: int = 7, count: int = 1200) -> list[tuple]:
    rng = random.Random(seed)
    terms = {i: rng.choice([30, 45, 60]) for i in range(1, len(SUPPLIERS) + 1)}
    first, last = date(2025, 1, 1), date(2026, 6, 15)
    rows = []
    for n in range(1, count + 1):
        supplier = rng.randint(1, len(SUPPLIERS))
        invoiced = first + timedelta(days=rng.randint(0, (last - first).days))
        received = invoiced + timedelta(days=rng.randint(0, 12))
        due = invoiced + timedelta(days=terms[supplier])
        system_due = received + timedelta(days=45)
        gross = round(rng.uniform(400, 25000), 2)
        credit = round(gross * rng.uniform(0.02, 0.15), 2) if rng.random() < 0.08 else 0.0
        offered = round(gross * 0.02, 2) if rng.random() < 0.55 else 0.0
        paid = invoiced + timedelta(days=max(3, int(rng.gauss(terms[supplier] - 2, 13))))
        paid_text = paid.isoformat() if paid <= AS_OF else None
        early = paid_text is not None and (paid - invoiced).days <= terms[supplier] - 10
        taken = offered if early else 0.0
        rows.append((n, supplier, rng.choice(CATEGORIES), invoiced.isoformat(),
                     received.isoformat(), due.isoformat(), system_due.isoformat(),
                     paid_text, gross, credit, offered, taken))
    return rows


def build_database(seed: int = 7, count: int = 1200) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO suppliers VALUES (?,?,?)",
                   [(i, n, r) for i, (n, r) in enumerate(SUPPLIERS, 1)])
    db.executemany("INSERT INTO invoices VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                   generate_rows(seed, count))
    db.commit()
    db.execute("PRAGMA query_only = ON")  # nothing after this line can change the data
    return db
