"""Questions written after the planner was finished and never used to improve it.

A decline here is a gap in wording. A wrong number would be a real failure.
"""
from __future__ import annotations

import sys

from evals.golden import Q1_26, Y25, by, late, missed, offered, pay_days, pick, spend, taken, unpaid
from evals.run import same
from ledger_agent import Agent, build_database

QUESTIONS = [
    ("Can you tell me the total spend for 2025?", spend(pick(*Y25))),
    ("What have we spent with Grove Paper in 2025?", spend(pick(*Y25, supplier="Grove Paper"))),
    ("Give me late invoices per supplier", by("supplier", late, pick())),
    ("In 2025, which region had the most late invoices?", by("region", late, pick(*Y25), 1)),
    ("Unpaid balance by region", by("region", unpaid, pick())),
    ("How fast do we pay Birch Logistics?", pay_days(pick(supplier="Birch Logistics"))),
    ("What did we lose in missed discounts during 2025?", missed(pick(*Y25))),
    ("Discounts taken by category in Q1 2026", by("category", taken, pick(*Q1_26))),
    ("Invoices past due from Iris Electronics", late(pick(supplier="Iris Electronics"))),
    ("Services spend in the West, 2025", spend(pick(*Y25, category="Services", region="West"))),
    ("Money owed to Dune Textiles", unpaid(pick(supplier="Dune Textiles"))),
    ("How many bills came in during January 2026?", len(pick("2026-01-01", "2026-02-01"))),
    ("Top 5 vendors by spend in 2025", by("supplier", spend, pick(*Y25), 5)),
    ("Average payment time per region", by("region", pay_days, pick())),
    ("Discounts offered by Ember Foods in 2025", offered(pick(*Y25, supplier="Ember Foods"))),
    ("Late rate for Equipment in Q1 2026", late(pick(*Q1_26, category="Equipment")) / len(pick(*Q1_26, category="Equipment"))),
    ("Biggest supplier by spend in 2025", by("supplier", spend, pick(*Y25), 1)),
    ("Spend for Materials since March 2026", spend(pick("2026-03-01", category="Materials"))),
    ("Net spend with Fjord Chemicals and Cobalt Tools", None),
    ("How many invoices are more than 10 days late?", None),
]


def main() -> int:
    agent, right, declined, wrong = Agent(build_database()), 0, [], []
    for question, expected in QUESTIONS:
        reply = agent.ask(question)
        if reply.kind != "answer":
            declined.append(f"  {question}  ->  {reply.text}")
        elif expected is not None and same(expected, reply):
            right += 1
        else:
            wrong.append(f"  {question}  ->  {reply.text.splitlines()[0]}")
    print(f"right {right}, declined {len(declined)}, wrong {len(wrong)}, of {len(QUESTIONS)}")
    for title, items in (("Declined:", declined), ("Wrong:", wrong)):
        if items:
            print(title, *items, sep="\n")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
