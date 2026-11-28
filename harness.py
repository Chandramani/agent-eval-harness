"""Test an agent's tool use against a set of cases and gate a release on the result.

An agent is any function that takes a request (a string) and returns
{"tool": <name or None>, "args": {...}}. Plug yours in with --agent module:function.

Usage:
    python harness.py
    python harness.py --min-pass-rate 0.9
    python harness.py --agent my_module:my_agent --cases cases.json --json
"""
from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
from collections import defaultdict
from typing import Callable

Agent = Callable[[str], dict]


def baseline_agent(request: str) -> dict:
    """A deliberately simple rule-based agent, used as the baseline to beat."""
    text = request.lower()
    sku = re.search(r"sku-\d+", text)
    if sku and re.search(r"\b(add|put|cart)\b", text):
        quantity = 1
        match = re.search(r"\b(\d+)\s+of\b", text)
        if match:
            quantity = int(match.group(1))
        return {"tool": "add_to_cart",
                "args": {"product_id": sku.group(0).upper(), "quantity": quantity}}
    if sku and re.search(r"\b(price|cost|how much)\b", text):
        return {"tool": "get_price", "args": {"product_id": sku.group(0).upper()}}
    match = re.search(r"\b(?:find me|find|show|search for)\s+(.+)", text)
    if match:
        return {"tool": "search_products", "args": {"query": match.group(1).strip(" ?.")}}
    return {"tool": None, "args": {}}


def _same(expected, actual) -> bool:
    if isinstance(expected, str) and isinstance(actual, str):
        return expected.strip().lower() == actual.strip().lower()
    return expected == actual


def score_case(case: dict, output: dict) -> dict:
    """Compare one agent output with what the case expects."""
    tool_ok = output.get("tool") == case["expected_tool"]
    args = output.get("args") or {}
    wrong = [name for name, value in case["expected_args"].items()
             if not _same(value, args.get(name))]
    return {"id": case["id"], "tag": case.get("tag", ""), "request": case["request"],
            "tool_ok": tool_ok, "args_ok": tool_ok and not wrong,
            "passed": tool_ok and not wrong, "wrong_args": wrong, "output": output}


def run(cases: list[dict], agent: Agent) -> dict:
    results = []
    for case in cases:
        try:
            output = agent(case["request"])
        except Exception as error:  # a crash is a failed case, not a failed run
            output = {"tool": "ERROR", "args": {}, "error": str(error)}
        results.append(score_case(case, output))
    total = len(results)
    passed = sum(r["passed"] for r in results)
    by_tag: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in results:
        by_tag[r["tag"]][0] += r["passed"]
        by_tag[r["tag"]][1] += 1
    return {"total": total, "passed": passed,
            "pass_rate": passed / total if total else 0.0,
            "tool_accuracy": sum(r["tool_ok"] for r in results) / total if total else 0.0,
            "by_tag": {tag: {"passed": p, "total": t} for tag, (p, t) in by_tag.items()},
            "results": results}


def format_report(report: dict) -> str:
    lines = [f"Pass rate: {report['passed']}/{report['total']} ({report['pass_rate']:.0%})",
             f"Tool chosen correctly: {report['tool_accuracy']:.0%}", "", "By tag:"]
    for tag, counts in sorted(report["by_tag"].items()):
        lines.append(f"  {tag}: {counts['passed']}/{counts['total']}")
    failures = [r for r in report["results"] if not r["passed"]]
    if failures:
        lines += ["", "Failures:"]
        for r in failures:
            reason = "wrong tool" if not r["tool_ok"] else "wrong args: " + ", ".join(r["wrong_args"])
            lines.append(f"  {r['id']}: {reason} -> {json.dumps(r['output'])}")
    return "\n".join(lines)


def load_agent(spec: str) -> Agent:
    module_name, _, function_name = spec.partition(":")
    return getattr(importlib.import_module(module_name), function_name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cases", default="cases.json")
    parser.add_argument("--agent", default="harness:baseline_agent", help="module:function")
    parser.add_argument("--min-pass-rate", type=float, default=0.0,
                        help="exit with status 1 if the pass rate is below this (0 to 1)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    with open(args.cases, encoding="utf-8") as handle:
        cases = json.load(handle)
    report = run(cases, load_agent(args.agent))
    print(json.dumps(report, indent=2) if args.json else format_report(report))
    if report["pass_rate"] < args.min_pass_rate:
        print(f"\nBelow the release gate of {args.min_pass_rate:.0%}.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
