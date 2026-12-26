"""Why agreed definitions matter: one question, several believable columns, different answers."""
from ledger_agent import build_database

db = build_database()
Q1 = "invoice_date >= '2026-01-01' AND invoice_date < '2026-04-01'"
Y25 = "invoice_date >= '2025-01-01' AND invoice_date < '2026-01-01'"
CASES = [
    ("How many invoices were late in 2025?", "{:,.0f}", [
        ("contract due date, unpaid included (agreed)", f"SELECT SUM(COALESCE(paid_date,'2026-06-30') > contract_due_date) FROM invoices WHERE {Y25}"),
        ("system due date, unpaid included", f"SELECT SUM(COALESCE(paid_date,'2026-06-30') > system_due_date) FROM invoices WHERE {Y25}"),
        ("contract due date, filtered by payment year", "SELECT SUM(paid_date > contract_due_date) FROM invoices WHERE paid_date LIKE '2025%'"),
    ]),
    ("What was our discount in Q1 2026?", "${:,.2f}", [
        ("offered", f"SELECT SUM(discount_offered) FROM invoices WHERE {Q1}"),
        ("taken", f"SELECT SUM(discount_taken) FROM invoices WHERE {Q1}"),
        ("missed", f"SELECT SUM(CASE WHEN paid_date IS NOT NULL THEN discount_offered-discount_taken ELSE 0 END) FROM invoices WHERE {Q1}"),
    ]),
]
for question, style, readings in CASES:
    print(question)
    for name, sql in readings:
        print(f"  {style.format(db.execute(sql).fetchone()[0]):>12}  {name}")
    print()
