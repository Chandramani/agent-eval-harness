# agent-eval-harness

A small harness for testing an AI agent's tool use, with a release gate and a check on how far a model judge agrees with people.

Agents fail quietly: they pick the wrong tool, or the right tool with the wrong arguments. This harness runs an agent against a set of cases, reports where it fails, and returns a failing exit code when the pass rate is below a threshold you set, so it can block a release.

## What's here

- `harness.py`: runs an agent against the cases and scores tool choice and arguments.
- `cases.json`: ten sample cases for a toy store assistant with three tools: `search_products`, `get_price` and `add_to_cart`.
- `judge_agreement.py`: compares a model judge's pass/fail labels with human labels.
- `judge_labels.csv`: sample labels.

## Run it

Python 3.10 or later. No dependencies.

```
python harness.py
python harness.py --min-pass-rate 0.9
python judge_agreement.py judge_labels.csv
```

The built-in baseline is a simple rule-based agent. It's meant to be beaten:

```
Pass rate: 8/10 (80%)
Tool chosen correctly: 80%

By tag:
  cart: 2/3
  no_tool: 2/2
  price: 2/2
  search: 2/3

Failures:
  search-3: wrong tool -> {"tool": null, "args": {}}
  cart-3: wrong tool -> {"tool": null, "args": {}}
```

## Test your own agent

An agent is any function that takes the request as a string and returns the tool call:

```python
def my_agent(request: str) -> dict:
    return {"tool": "get_price", "args": {"product_id": "SKU-1042"}}
```

```
python harness.py --agent my_module:my_agent
```

## Design choices

**Scoring is exact, not judged.** Tool choice and arguments have right answers, so they're checked with fixed rules. A model judge is only needed for open-ended output, such as whether a written answer is helpful.

**A model judge has to earn trust.** `judge_agreement.py` reports plain agreement and Cohen's kappa, which corrects for agreement by chance. It also lists the cases where the judge was more lenient or stricter than people. Leniency is the dangerous direction, because it lets bad output through.

**The gate is one number.** `--min-pass-rate` turns the result into a pass or fail for the whole run, so the check can sit in a release pipeline.

**"No tool" is a case too.** Two of the sample cases expect the agent to call nothing. An agent that always acts is as wrong as one that never does.

## Limits

- Single-step tool calls only. Multi-step plans need their own scoring.
- The sample cases are few and synthetic. Real cases should come from real requests.

## Tests

```
python -m unittest
```
