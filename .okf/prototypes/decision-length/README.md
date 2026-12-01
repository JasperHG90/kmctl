---
type: prototype
title: "Decision length"
description: "How long this repository's 65 decision records are: median body 516 words (474 without Correction sections), 49 over 400, description median 31 words; what caps of 200/400 body words and 25/40 description words would flag."
tags: [prototype, decisions]
generated:
  by: claude-opus/5.5
  at: 2026-11-30T12:00:00Z
---

# Decision length

## Question

A team using kmctl said its decision records are too many and too long to
read. How long are this repository's records, and how many would caps of
200 and 400 body words and 25 and 40 description words flag?

## Method

`measure.py` reads every numbered record in `.okf/decisions/` in the working
tree. It counts body words as kmctl's summary check does (split on
whitespace, outside the front matter, title and headings included), once
whole and once cut at the first `## Correction` heading, and the words in the
front matter `description`. `git log --follow` gives each record's first
commit and whether it was edited after. Run it from the repository root with
`uv run python .okf/prototypes/decision-length/measure.py`; `results.tsv` is
its output on 2026-11-30.

## Results

- 65 records, first committed 2026-10-15 to 2026-11-29: 9.8 a week.
- Body, whole: median 516 words, p90 1,432, max 2,267. Over 200: 64; over
  400: 49; over 800: 15.
- Body without Correction sections: median 474, p90 851, max 1,282. Over
  200: 57; over 400: 43; over 800: 8.
- 38 records carry a Correction; those sections hold 10,407 of their 29,772
  words (35%).
- Description: median 31 words, p10 23, p90 46, max 75. Over 25: 50; over
  40: 8.
- 62 of 65 records were edited after their first commit; 43 of them are over
  400 words without Correction sections.

Counting the whole file, front matter included, gives a median of 590 and a
max of 2,355, which is why other counts of the same records differ.

## Conclusion

Almost every record is past a 200-word soft cap and two thirds past a
400-word hard cap, so caps applied to every record would fail or warn on
nearly the whole bundle. They can only apply to records a change adds or
rewrites. Because nearly every record is edited later, a cap on any edit
would also block accepting or superseding an old record; front matter
changes and appended Correction sections have to stay outside it.
