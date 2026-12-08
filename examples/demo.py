"""The failure this repo exists for, reproduced with made-up data.

A study table has a column that can be recomputed: difference = high - low.
The PDF stores its minus signs in an odd font, and the parser drops them:
-1.7 comes out as 1.7. The AI summarizes what the parser gave it, and the
summary reads well and is wrong.

Run:  python examples/demo.py
"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_fact_check import check, unsupported_numbers  # noqa: E402


def make_table(seed=1, n=21):
    """A made-up study table: 21 groups, scores under high and low conditions."""
    rng = random.Random(seed)
    rows = []
    for g in range(1, n + 1):
        high = round(rng.uniform(-3, 3), 1)
        low = round(rng.uniform(-3, 3), 1)
        rows.append({"group": g, "high": high, "low": low, "diff": round(high - low, 1)})
    return rows


def drop_minus_signs(rows):
    """What the broken parser does: every value loses its sign."""
    return [{k: abs(v) if k != "group" else v for k, v in r.items()} for r in rows]


def as_text(rows):
    lines = ["Change in score by group. Effects may vary.",
             "group  high  low  difference"]
    lines += [f"{r['group']}  {r['high']}  {r['low']}  {r['diff']}" for r in rows]
    return "\n".join(lines)


def summarize(rows):
    """A stand-in for the AI summary: confident, fluent, built on what it was given.

    Written by a template, not by a model, so the demo runs offline and gives
    the same result every time.
    """
    best = max(rows, key=lambda r: r["diff"])
    worst = min(rows, key=lambda r: r["diff"])
    falls = sum(r["diff"] < 0 for r in rows)
    if falls == 0:
        text = (f"Every group improved. The largest gain was {best['diff']} points in group "
                f"{best['group']}, the smallest {worst['diff']} in group {worst['group']}.")
    else:
        text = (f"{len(rows) - falls} of {len(rows)} groups improved. The largest gain was "
                f"{best['diff']} points in group {best['group']}; the largest drop was "
                f"{abs(worst['diff'])} in group {worst['group']}.")
    return text + " This suggests the high condition may help, though results could vary."


def table_spec(rows):
    return {"name": "change by group", "rows": rows, "a": "high", "b": "low", "result": "diff"}


def run(seed=1):
    clean = make_table(seed)
    broken = drop_minus_signs(clean)
    out = {}
    for label, rows in (("clean", clean), ("broken", broken)):
        source, summary = as_text(rows), summarize(rows)
        out[label] = {
            "summary": summary,
            "numbers_only_check": "pass" if not unsupported_numbers(source, summary) else "fail",
            "full_check": check(source, summary, tables=[table_spec(rows)]),
            "rows_changed": sum(a != b for a, b in zip(clean, rows)),
        }
    return out


if __name__ == "__main__":
    r = run()
    for label in ("clean", "broken"):
        x = r[label]
        print(f"\n== {label} parse ({x['rows_changed']} of 21 rows altered by the parser)")
        print(f"summary:            {x['summary']}")
        print(f"numbers-only check: {x['numbers_only_check']}")
        print(f"full check:         {x['full_check']['verdict']}")
        for p in x["full_check"]["problems"]:
            print(f"  [{p['level']}] {p['check']}: {p['detail']}")
