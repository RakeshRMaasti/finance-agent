"""A plan is the only thing a planner may produce. It never contains SQL."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from importlib import resources

DEFINITIONS = json.loads(resources.files(__package__).joinpath("definitions.json").read_text("utf-8"))


class InvalidPlan(ValueError):
    pass


@dataclass(frozen=True)
class Plan:
    metric: str
    group_by: str | None = None
    filters: dict = field(default_factory=dict)   # supplier, region, category
    start: str | None = None                      # inclusive, YYYY-MM-DD
    end: str | None = None                        # exclusive, YYYY-MM-DD
    top: int | None = None


def check(plan: Plan, known: dict[str, set[str]]) -> Plan:
    """Reject anything outside the agreed definitions, whoever wrote the plan."""
    if not isinstance(plan.metric, str) or plan.metric not in DEFINITIONS["metrics"]:
        raise InvalidPlan(f"unknown metric: {plan.metric!r}")
    if plan.group_by is not None and (
            not isinstance(plan.group_by, str) or plan.group_by not in DEFINITIONS["dimensions"]):
        raise InvalidPlan(f"unknown grouping: {plan.group_by!r}")
    for name, value in plan.filters.items():
        if name not in known or not isinstance(value, str) or value not in known[name]:
            raise InvalidPlan(f"unknown {name}: {value!r}")
    for value in (plan.start, plan.end):
        if value is not None:
            try:
                date.fromisoformat(value)
            except (TypeError, ValueError):
                raise InvalidPlan(f"bad date: {value!r}") from None
    if plan.top is not None and not (type(plan.top) is int and 1 <= plan.top <= 100):
        raise InvalidPlan(f"bad top: {plan.top!r}")
    return plan


def to_sql(plan: Plan) -> tuple[str, dict]:
    """Turn a checked plan into one SELECT. Values are always bound, never pasted in."""
    metric = DEFINITIONS["metrics"][plan.metric]["sql"]
    params: dict = {"as_of": DEFINITIONS["as_of"]}
    where = []
    columns = {"supplier": "s.name", "region": "s.region", "category": "i.category"}
    for name, value in plan.filters.items():
        where.append(f"{columns[name]} = :{name}")
        params[name] = value
    if plan.start:
        where.append("i.invoice_date >= :start")
        params["start"] = plan.start
    if plan.end:
        where.append("i.invoice_date < :end")
        params["end"] = plan.end
    group = DEFINITIONS["dimensions"][plan.group_by]["sql"] if plan.group_by else None
    sql = f"SELECT {group + ' AS label, ' if group else ''}{metric} AS value\n"
    sql += "FROM invoices i JOIN suppliers s ON s.supplier_id = i.supplier_id"
    if where:
        sql += "\nWHERE " + " AND ".join(where)
    if group:
        order = "label" if plan.group_by == "month" and not plan.top else "value DESC, label"
        sql += f"\nGROUP BY {group}\nORDER BY {order}"
    if plan.top:
        sql += f"\nLIMIT {plan.top}"
    return sql, {k: v for k, v in params.items() if f":{k}" in sql}
