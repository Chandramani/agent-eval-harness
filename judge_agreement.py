"""Measure how far a model judge agrees with human reviewers.

Input: a CSV with columns case_id, human, judge. Labels are "pass" or "fail".
A model judge should only replace human review once agreement is high and stable.

Usage:
    python judge_agreement.py judge_labels.csv
"""
from __future__ import annotations

import csv
import sys


def agreement(rows: list[dict]) -> dict:
    n = len(rows)
    if n == 0:
        raise ValueError("No rows to compare.")
    both_pass = sum(r["human"] == "pass" and r["judge"] == "pass" for r in rows)
    both_fail = sum(r["human"] == "fail" and r["judge"] == "fail" for r in rows)
    judge_lenient = [r["case_id"] for r in rows if r["human"] == "fail" and r["judge"] == "pass"]
    judge_strict = [r["case_id"] for r in rows if r["human"] == "pass" and r["judge"] == "fail"]
    observed = (both_pass + both_fail) / n
    human_pass = sum(r["human"] == "pass" for r in rows) / n
    judge_pass = sum(r["judge"] == "pass" for r in rows) / n
    # Agreement expected by chance, for Cohen's kappa.
    expected = human_pass * judge_pass + (1 - human_pass) * (1 - judge_pass)
    kappa = 1.0 if expected == 1 else (observed - expected) / (1 - expected)
    return {"cases": n, "agreement": observed, "kappa": kappa,
            "judge_too_lenient": judge_lenient, "judge_too_strict": judge_strict}


def load(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as handle:
        rows = [{k: v.strip().lower() if k != "case_id" else v.strip() for k, v in row.items()}
                for row in csv.DictReader(handle)]
    for row in rows:
        if row["human"] not in ("pass", "fail") or row["judge"] not in ("pass", "fail"):
            raise ValueError(f"Labels must be pass or fail: {row}")
    return rows


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    result = agreement(load(argv[0]))
    print(f"Cases: {result['cases']}")
    print(f"Agreement: {result['agreement']:.0%}")
    print(f"Cohen's kappa: {result['kappa']:.2f}")
    print("Judge passed what people failed:", ", ".join(result["judge_too_lenient"]) or "none")
    print("Judge failed what people passed:", ", ".join(result["judge_too_strict"]) or "none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
