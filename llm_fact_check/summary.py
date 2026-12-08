"""Checks on a summary against its source text.

These catch invented numbers, overclaiming and stripped hedging. They do NOT
catch a flipped sign: "fell by 1.7" is a fair way to write -1.7, so numbers are
compared by size only. Sign errors are the table check's job (see table.py).
"""

import re

_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
_WORD = re.compile(r"[A-Za-z']+")

OVERCLAIMS = (
    "prove", "proves", "proved", "proven", "conclusively", "definitively",
    "guarantee", "guarantees", "guaranteed", "undeniably", "certainly",
)
HEDGES = (
    "may", "might", "could", "suggest", "suggests", "suggested", "appear",
    "appears", "likely", "possibly", "approximately", "indicate", "indicates",
    "roughly", "about",
)


def numbers(text):
    """Every number in the text, as a float, sign ignored."""
    return [float(m.replace(",", "")) for m in _NUMBER.findall(text)]


def unsupported_numbers(source, summary, derived=()):
    """Numbers in the summary that never appear in the source.

    derived: numbers the summary is allowed to compute (a total, a difference).
    List them explicitly so they are checked by a person, not waved through.
    """
    allowed = set(numbers(source)) | {abs(float(d)) for d in derived}
    return sorted({n for n in numbers(summary) if n not in allowed})


def overclaims(summary):
    """Words that claim more certainty than research can give."""
    words = [w.lower() for w in _WORD.findall(summary)]
    return sorted({w for w in words if w in OVERCLAIMS})


def hedge_rate(text):
    """Hedging words per 1,000 words."""
    words = [w.lower() for w in _WORD.findall(text)]
    if not words:
        return 0.0
    return 1000 * sum(w in HEDGES for w in words) / len(words)


def hedge_ratio(source, summary):
    """Summary hedge rate divided by source hedge rate.

    Below 1.0 means the summary sounds surer than the source did.
    Returns None when the source has no hedges to compare against.
    """
    src = hedge_rate(source)
    if src == 0:
        return None
    return hedge_rate(summary) / src
