"""Question in, checked answer out."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field

from .plan import DEFINITIONS, InvalidPlan, check, to_sql
from .planner import Clarify, Refuse, RulePlanner


@dataclass
class Reply:
    kind: str                       # "answer", "clarify" or "refuse"
    text: str
    value: float | None = None
    rows: list[tuple] = field(default_factory=list)
    metric: str | None = None
    definition: str | None = None
    sql: str | None = None
    params: dict = field(default_factory=dict)
    options: tuple[str, ...] = ()


def show(value, unit: str) -> str:
    if value is None:
        return "no data"
    return {"usd": f"${value:,.2f}", "count": f"{value:,.0f}",
            "percent": f"{value:.1%}", "days": f"{value:.1f} days"}[unit]


class Agent:
    def __init__(self, db: sqlite3.Connection, planner=None):
        self.db = db
        self.known = {
            "supplier": {r[0] for r in db.execute("SELECT name FROM suppliers")},
            "region": {r[0] for r in db.execute("SELECT DISTINCT region FROM suppliers")},
            "category": {r[0] for r in db.execute("SELECT DISTINCT category FROM invoices")},
        }
        self.planner = planner or RulePlanner(self.known)

    def ask(self, question: str) -> Reply:
        try:
            plan = self.planner.plan(question)
            if isinstance(plan, Clarify):
                return Reply("clarify", plan.question, options=plan.options)
            if isinstance(plan, Refuse):
                return Reply("refuse", plan.reason)
            plan = check(plan, self.known)
        except InvalidPlan as error:
            return Reply("refuse", f"I couldn't make a safe plan for that: {error}.")

        sql, params = to_sql(plan)
        metric = DEFINITIONS["metrics"][plan.metric]
        rows = self.db.execute(sql, params).fetchall()
        reply = Reply("answer", "", metric=plan.metric, definition=metric["definition"],
                      sql=sql, params=params)
        if plan.group_by:
            reply.rows = rows
            lines = [f"{label}: {show(value, metric['unit'])}" for label, value in rows]
            reply.text = f"{metric['label']} by {plan.group_by}\n" + ("\n".join(lines) or "no data")
        else:
            reply.value = rows[0][0]
            reply.text = f"{metric['label']}: {show(reply.value, metric['unit'])}"
        reply.text += f"\nData as of {DEFINITIONS['as_of']}."
        return reply
