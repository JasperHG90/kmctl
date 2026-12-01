---
type: verdict
title: 'Verdict: decision-quality-after2 reviewer round 2'
description: 'reviewer verdict for round 2 of decision-quality-after2: fix.'
tags:
- verdict
- review
generated:
  by: claude-opus/5.5
  at: '2026-12-01T10:47:29+00:00'
slug: decision-quality-after2
pass: reviewer
round: 2
body_schema: verdict/1
---

## Summary

All three findings sent back are fixed, and every number in the reworded
passages matches `results/*/scores.json`. The f3 edit broke one sentence in
the description: it dropped the "and" that joined the baseline and after
clauses. That is a plain docs fix I do not need to see again, so the
verdict is fix.

## Checked

- Narrow round: read the staged diff of the README and
  `.okf/prototypes/index.md` against main; the rest of the staged change is
  `results/after2/` only, unchanged in kind from round 1. Nothing else moved.
- Numbers against scores.json: after2 precision 0.69 [0.54, 0.81], recall
  0.64 [0.5, 0.77], 42 records, shape 0.55, 90 samples; after arm precision
  0.62, recall 0.53, 41 records. The bullets quote the after arm's
  intervals [0.46, 0.75] and [0.39, 0.67] as in its table row. "3 samples
  on 30 changes" is 90 / 30.
- f1: the bullet now says the precision intervals overlap widely and the
  gain is not shown, shape has no interval and is noisy, and records are 42
  against 41. Honest and accurate.
- f2: the Conclusion says recall "was 0.64", "within noise of the after
  arm", and lists both untested levers (ADR 0071's scope, still a draft,
  and the reading of "no code or lint already enforces it") as the
  operator's to choose. No cause claimed. The Read bullet agrees.
- f3: the description adds after2's headline (recall 0.64, within noise of
  the after arm), and the index line matches the description word for
  word, so it was regenerated from it.
- `uv run pytest -q tests/test_decision_quality_prototype.py -k readme`:
  11 passed, 28 deselected.
- `uv run kmctl check`: all checks passed.
- `loopctl gate stamp`: all gates and eval rows r1 and r2 pass; "stamp green: ab49b864...8af4", matching the round fingerprint.
- No checklist lines were printed for this round.

## Findings

- **f1** resolved: README lines in the "Precision and shape moved up,
  within noise for precision" bullet.
- **f2** resolved: the Conclusion's last paragraph claims no cause and
  names both levers for the operator.
- **f3** resolved: front matter description and index.md line.
- **f4** (docs, not blocking): the description now reads "(bar precision
  0.58, recall 0.96, 73% of bodies over 200 words) the after arm on the new
  rules". Main had "and the after arm"; put back a joiner (for example
  "; the after arm") and regenerate the index line.
