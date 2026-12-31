---
type: eval
title: 'Eval: renumber-comment-minimize'
description: 'Definition of done for renumber-comment-minimize: 4 row(s).'
tags:
- eval
generated:
  by: process:loopctl/2.5.2.dev2+g72ca47a90
  at: '2026-12-02T22:00:27+00:00'
slug: renumber-comment-minimize
signoff:
  signer: delegated:jasperginn@gmail.com/claude-opus-5-5
  hash: ab9a18538c7504fff15a6e3bebfbc14c5fe2cd5cf19917c9ba90e97442521c40
  at: '2026-12-02T22:00:27+00:00'
verified: null
---

Rows: rows.json; the fields each row takes: loopctl schema eval-rows.

- r1: Once a record no longer clashes, suggest edits its renumber comment to start with the resolved marker and a line saying the clash is resolved, and minimizes it with GraphQL minimizeComment, classifier RESOLVED, on the comment's node_id.
  Fails when: the comment is deleted, keeps the open marker, lacks the resolved line, or no minimizeComment call with RESOLVED and its node_id is made
- r2: A later suggest run leaves a resolved comment alone, and a new clash on the same record posts a new comment.
  Fails when: the resolved comment is edited, deleted or minimized again, or a new clash posts nothing
- r3: When GitHub refuses the minimize, suggest deletes the comment instead.
  Fails when: a refused minimize leaves the comment on the pull request
- r4: action.yml and the CI action how-to say a fixed clash's comment is marked resolved and minimized.
  Fails when: either file still says the comment is deleted once the clash is gone, or does not mention minimizing
