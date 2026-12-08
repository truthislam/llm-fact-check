# llm-fact-check

[![tests](https://github.com/truthislam/llm-fact-check/actions/workflows/test.yml/badge.svg)](https://github.com/truthislam/llm-fact-check/actions/workflows/test.yml)

**Skills shown:** AI evaluation · LLM output testing · data-quality checks · Python · test design with controls

Check an AI summary against its source **before** anyone trusts it, including the error that the usual
"is every number in the source?" check misses.

Python 3.10+, standard library only. 16 tests.

```bash
python examples/demo.py
python -m unittest
```

## The finding behind it

I was testing a local model (qwen2.5:7b) on summarizing research papers. Before the model ran at all, the
PDF parser was already producing wrong numbers. In one paper's table, the minus signs were stored in an
unusual font, and the parser dropped them: `-1.7` came out as `1.7`. **12 of 21 rows had a sign silently
flipped**, and the model summarized the corrupted table in confident, well-hedged prose.

No choice of model fixes that, because the model was faithful to its input. The input was wrong.

The table had a column that could be recomputed from two others (high − low = difference). Checking that
arithmetic **reconciled 8 of 21 rows on the broken parse and 20 of 21 after sign repair**. A table that
doesn't add up gets flagged instead of summarized.

This repo is a clean, standalone rebuild of that check, with made-up data, so it can be read and tested on
its own.

## What the demo shows

`examples/demo.py` builds a made-up 21-row table, runs it through a "parser" that drops minus signs, and
summarizes both versions. Output:

```
== clean parse (0 of 21 rows altered by the parser)
summary:            12 of 21 groups improved. The largest gain was 5.2 points in group 10; the largest
                    drop was 4.3 in group 1. This suggests the high condition may help, though results could vary.
numbers-only check: pass
full check:         pass

== broken parse (19 of 21 rows altered by the parser)
summary:            Every group improved. The largest gain was 5.2 points in group 10, the smallest 0.0
                    in group 16. This suggests the high condition may help, though results could vary.
numbers-only check: pass
full check:         fail
  [fail] table_integrity: table 'change by group': 7 of 21 rows add up; 14 of the failing rows would add
         up with one sign flipped (likely dropped minus signs). Do not summarize this table.
```

The broken summary says "every group improved". In fact 9 of 21 groups got worse. **The numbers-only check
passes it**, because every number in the summary does appear in what the model was given. Only the table
arithmetic catches it.

## The checks

| Check | Catches | Verdict |
|---|---|---|
| `table_integrity`: a recomputable column must add up, row by row | Numbers read wrong by the parser, such as dropped minus signs. Names the smallest sign flip that would explain each failing row. | fail |
| `number_fidelity`: every number in the summary must be in the source | Invented numbers. Numbers the summary computes itself must be declared, so a person checks them. | fail |
| `overclaim`: "proves", "conclusively", "guarantees"... | A summary claiming more certainty than research can give | fail |
| `hedging`: hedge words per 1,000, summary vs source | A summary that sounds surer than its source | warn |

```python
from llm_fact_check import check

report = check(source_text, summary, tables=[
    {"name": "Table 4", "rows": rows, "a": "high", "b": "low", "result": "diff"},
])
report["verdict"]   # "pass" | "warn" | "fail"
```

## How the tests are checked

A test that can't fail proves nothing, so the suite includes controls:

- **Control:** the numbers-only check passes the broken summary. The harness can show a wrong summary
  getting through, so the full check passing the clean one and failing the broken one means something.
- **Switch-off test:** with the table check disabled, the broken summary passes everything else. That
  proves the table check is what catches it.
- Three random tables (seeds 1–3), each clean and broken.

## Limits

- The table check only works on tables with a column that can be recomputed. Many tables have none.
- `sign_flip` names *one* possible explanation for a failing row. Several cells could have lost their sign,
  and the check can't know which.
- Number matching ignores signs on purpose ("fell by 1.7" is a fair way to write −1.7), so sign errors are
  caught only through table arithmetic.
- The hedging check is a word count, not an understanding of meaning. It warns; it doesn't fail.
- The demo summary is written by a template, not a model, so it runs offline and gives the same result
  every time.

## How this was built

Built with AI, openly. I'm not a programmer by training. The code was written by Claude (Anthropic's AI)
under my direction. The finding and the original check come from Lucid, my research project on making
research papers readable with small local models.

## License

MIT
