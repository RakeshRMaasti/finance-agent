"""Run every golden question. Exits with an error if any fail, so CI stops a bad change."""
from __future__ import annotations

import math
import sys

from evals.golden import ANSWERS, CLARIFY, REFUSE
from ledger_agent import Agent, build_database


def same(expected, reply) -> bool:
    if reply.kind != "answer":
        return False
    if isinstance(expected, list):
        return [k for k, _ in expected] == [k for k, _ in reply.rows] and all(
            math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-6) for (_, a), (_, b) in zip(expected, reply.rows))
    return reply.value is not None and math.isclose(expected, reply.value, rel_tol=1e-9, abs_tol=1e-6)


def main() -> int:
    agent = Agent(build_database())
    failures, scores = [], {}

    def record(group, question, passed, reply):
        good, total = scores.get(group, (0, 0))
        scores[group] = (good + passed, total + 1)
        if not passed:
            failures.append(f"{group}: {question!r} -> [{reply.kind}] {reply.text.splitlines()[0]}")

    for expected, wordings in ANSWERS:
        for question in wordings:
            reply = agent.ask(question)
            record("correct answer", question, same(expected, reply), reply)
    for group, kind, questions in (("asks when unclear", "clarify", CLARIFY), ("declines", "refuse", REFUSE)):
        for question in questions:
            reply = agent.ask(question)
            record(group, question, reply.kind == kind, reply)

    for group, (good, total) in scores.items():
        print(f"{group:20} {good}/{total}")
    print(f"{'total':20} {sum(g for g, _ in scores.values())}/{sum(t for _, t in scores.values())}")
    print(*(f"FAIL {f}" for f in failures), sep="\n")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
