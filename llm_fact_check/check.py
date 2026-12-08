"""One gate that runs every check and gives a single verdict.

fail  -> do not publish the summary
warn  -> publish only after a person reads it
pass  -> every check passed
"""

from .summary import hedge_ratio, overclaims, unsupported_numbers
from .table import reconcile


def check(source, summary, tables=(), derived=(), min_hedge_ratio=1.0):
    """Check a summary against its source.

    tables: list of dicts {name, rows, a, b, result, op?} describing tables in
            the source with a column that can be recomputed from two others.
    """
    problems = []

    for t in tables:
        r = reconcile(t["rows"], t["a"], t["b"], t["result"], t.get("op", "-"))
        if not r["ok"]:
            flips = sum(1 for f in r["failures"] if f["sign_flip"])
            problems.append({
                "level": "fail",
                "check": "table_integrity",
                "detail": (f"table {t['name']!r}: {r['reconciled']} of {r['total']} rows add up; "
                           f"{flips} of the failing rows would add up with one sign flipped "
                           f"(likely dropped minus signs). Do not summarize this table."),
            })

    bad = unsupported_numbers(source, summary, derived)
    if bad:
        problems.append({"level": "fail", "check": "number_fidelity",
                         "detail": f"numbers not in the source: {bad}"})

    oc = overclaims(summary)
    if oc:
        problems.append({"level": "fail", "check": "overclaim",
                         "detail": f"overclaiming words: {oc}"})

    ratio = hedge_ratio(source, summary)
    if ratio is not None and ratio < min_hedge_ratio:
        problems.append({"level": "warn", "check": "hedging",
                         "detail": f"summary hedges {ratio:.2f}x as often as the source"})

    levels = {p["level"] for p in problems}
    verdict = "fail" if "fail" in levels else "warn" if "warn" in levels else "pass"
    return {"verdict": verdict, "problems": problems}
