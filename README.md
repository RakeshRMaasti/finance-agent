# Finance agent that asks before it guesses

Ask a question about supplier invoices in plain English. You get a number, what that number means, and the SQL behind it. If the question is unclear, it asks. If it can't answer, it says so.

**[Try it in your browser](https://rakeshrmaasti.github.io/finance-agent/)**. No sign-up and no key. All the data is made up.

## The problem

A finance agent can give a confident wrong answer, and nobody notices. The usual cause is not the model. It is a table with several columns that all sound right.

One question, three believable readings, from this repo's data (`python -m evals.ambiguity`):

| How many invoices were late in 2025? | Answer |
|---|---|
| Contract due date, unpaid included (the agreed meaning here) | **354** |
| Same, but using the system's due date | 246 |
| Contract due date, but filtered by payment year | 297 |

All three queries run without an error.

## How it works

1. **A planner** reads the question and picks a metric, a grouping, filters and dates. It never writes SQL.
2. **A check** compares that plan with the agreed definitions in [`definitions.json`](ledger_agent/definitions.json). Anything else is rejected.
3. **The code** builds one read-only query from the approved definition.
4. **The reply** shows the number, its meaning, the SQL and the date of the data.

Three choices matter most:

- **Unclear means ask.** "What was our discount?" could mean offered, taken or missed, so it asks which one.
- **No word is quietly ignored.** For "spend since March 2026" it says it didn't understand "since". Dropping the word would give a wrong total.
- **The tests don't trust the SQL.** Expected answers are worked out separately in plain Python.

## Results

| Test | Result |
|---|---|
| Golden questions: 40 to answer, 5 to query, 10 to decline | 55 of 55 |
| 20 new questions, written after the planner was finished | 9 right, 11 declined, **0 wrong** |

The second row is the honest one. The built-in planner uses rules, so it misses many ordinary wordings, such as "money owed to Dune Textiles". I left those gaps in rather than tune it to pass. Both tests are small and use made-up data, so they show the method, not how it would perform on a real ledger.

## Run it

Python 3.10 or newer. Nothing to install.

```
python -m ledger_agent "How many invoices were late in 2025?"
python -m unittest        # all tests
python -m evals.run       # golden questions
python -m evals.unseen    # the 20 new questions
```

### Use a language model as the planner

A model should understand more wordings. `LLMPlanner` takes any function that turns a prompt into text:

```python
from ledger_agent import Agent, build_database
from ledger_agent.planner import LLMPlanner

agent = Agent(build_database())
agent.planner = LLMPlanner(agent.known, my_model_function)
```

The model's plan goes through the same check, so it can't run its own SQL. It can still pick the wrong metric or date, which is why the golden questions exist. I have tested this path with scripted replies, including broken ones, but not yet with a live model.

## What I would add for real use

- Sign-off from the finance team on every definition, with a named owner
- Access rules per user, and a log of who asked what
- Live-model runs of the golden questions, with cost and response time
- Questions covering two periods, such as "2025 against 2026"

## About

By [Rakesh Rajappa](https://www.linkedin.com/in/rakeshrmaasti/), an AI architect in Bengaluru. Built with Claude, an AI coding assistant. It contains no client code or client data.
