"""Table integrity: check a table's arithmetic before anyone summarizes it.

If a table has a derivable column (for example difference = high - low), every
row must add up. A row that does not add up means the numbers were read wrong,
most often because a PDF parser silently dropped a minus sign. A summary built
on that table would repeat the wrong numbers with full confidence.
"""

from itertools import product

OPS = {
    "-": lambda a, b: a - b,
    "+": lambda a, b: a + b,
    "*": lambda a, b: a * b,
}


def _row_ok(a, b, result, op, tol):
    return abs(OPS[op](a, b) - result) <= tol


def reconcile(rows, a, b, result, op="-", tol=0.051):
    """Check that row[a] <op> row[b] == row[result] for every row.

    rows: list of dicts with numeric values.
    tol:  allowed rounding error. The default suits values printed to 1 decimal.

    Returns a dict:
      ok          True only if every row adds up
      reconciled  how many rows add up
      total       how many rows were checked
      failures    list of {row, expected, found, sign_flip} for rows that do not
                  add up. sign_flip is the smallest set of cells whose sign, if
                  flipped, makes the row add up: the signature of a dropped minus
                  sign. It is one possible explanation, not proof of which cell
                  lost its sign; None means no sign flip explains the row.
    """
    if op not in OPS:
        raise ValueError(f"unknown op {op!r}; use one of {sorted(OPS)}")
    failures = []
    for i, row in enumerate(rows):
        x, y, z = row[a], row[b], row[result]
        if _row_ok(x, y, z, op, tol):
            continue
        failures.append({
            "row": i,
            "expected": round(OPS[op](x, y), 6),
            "found": z,
            "sign_flip": _sign_flip(x, y, z, op, tol, (a, b, result)),
        })
    return {
        "ok": not failures,
        "reconciled": len(rows) - len(failures),
        "total": len(rows),
        "failures": failures,
    }


def _sign_flip(x, y, z, op, tol, names):
    """Smallest set of cells whose sign, flipped, makes the row add up (or None)."""
    best = None
    for signs in product((1, -1), repeat=3):
        flipped = [n for n, s in zip(names, signs) if s == -1]
        if not flipped:
            continue
        if _row_ok(x * signs[0], y * signs[1], z * signs[2], op, tol):
            if best is None or len(flipped) < len(best):
                best = flipped
    return best
