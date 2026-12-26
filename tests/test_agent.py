import json
import sqlite3
import unittest

from evals.run import main as run_evals
from ledger_agent import Agent, build_database
from ledger_agent.plan import DEFINITIONS, InvalidPlan, Plan, check, to_sql
from ledger_agent.planner import LLMPlanner


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.agent = Agent(build_database())

    def tearDown(self):
        self.agent.db.close()

    def with_model(self, reply):
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return Agent(self.agent.db, LLMPlanner(self.agent.known, lambda prompt: text))

    def test_all_golden_questions_pass(self):
        self.assertEqual(run_evals(), 0)

    def test_same_seed_gives_same_data(self):
        query = "SELECT * FROM invoices"
        self.assertEqual(self.agent.db.execute(query).fetchall(), build_database().execute(query).fetchall())

    def test_every_metric_and_grouping_runs(self):
        for metric in DEFINITIONS["metrics"]:
            for group in (None, *DEFINITIONS["dimensions"]):
                sql, params = to_sql(Plan(metric, group))
                self.assertTrue(self.agent.db.execute(sql, params).fetchall())

    def test_database_cannot_be_changed(self):
        with self.assertRaises(sqlite3.OperationalError):
            self.agent.db.execute("DELETE FROM invoices")

    def test_answers_carry_their_definition_and_sql(self):
        reply = self.agent.ask("Late invoices in 2025")
        self.assertIn("contract due date", reply.definition)
        self.assertTrue(reply.sql.startswith("SELECT"))

    def test_unclear_discount_offers_the_three_meanings(self):
        reply = self.agent.ask("What was our discount?")
        self.assertEqual(reply.options, ("discount_offered", "discount_taken", "discount_missed"))

    def test_a_condition_it_cannot_apply_is_not_ignored(self):
        for question in ("Spend last month", "Late invoices over $10,000", "Spend in the first half of 2025",
                         "Late invoices in 2025 excluding freight", "Spend in 2025 except North"):
            with self.subTest(question=question):
                self.assertEqual(self.agent.ask(question).kind, "refuse")

    def test_sql_in_a_filter_is_rejected(self):
        with self.assertRaises(InvalidPlan):
            check(Plan("net_spend", filters={"supplier": "x'; DROP TABLE invoices; --"}), self.agent.known)

    def test_model_plan_gives_same_answer_as_rules(self):
        model = self.with_model({"action": "plan", "metric": "late_invoices", "start": "2025-01-01", "end": "2026-01-01"})
        self.assertEqual(model.ask("anything").value, self.agent.ask("Late invoices in 2025").value)

    def test_bad_model_output_is_refused(self):
        for bad in ("sorry, no idea", {"action": "plan", "metric": "profit"}, {"action": "drop"}, {"metric": "net_spend"},
                    {"action": "plan", "metric": "net_spend", "group_by": "1; DROP TABLE invoices"},
                    {"action": "plan", "metric": "net_spend", "start": "last week"},
                    {"action": "plan", "metric": ["net_spend"]},
                    {"action": "plan", "metric": "net_spend", "group_by": ["region"]},
                    {"action": "plan", "metric": "net_spend", "filters": {"region": ["North"]}},
                    {"action": "plan", "metric": "net_spend", "top": -1}):
            with self.subTest(bad=bad):
                self.assertEqual(self.with_model(bad).ask("anything").kind, "refuse")


if __name__ == "__main__":
    unittest.main()
