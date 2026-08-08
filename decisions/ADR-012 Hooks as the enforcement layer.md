---
id: 20260808002439
type: decision
project: context-ledger
created: 2026-08-08T00:24:39
updated: 2026-08-08T00:24:39
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["session lifecycle enforcement"]
not_valid_for: ["rules requiring semantic judgement"]
supersedes: null
retires: null
reinstates: null
topic: enforcement-mechanism
source: user
quote: "why would i want to block write on these knowlege base files? its for claud use and memory retrival, i want the least management"
session: cowork-20260808-design
enforced_by: .claude/settings.json
severity: blocking
---

# ADR-012 — Hooks as the enforcement layer

## Decision

Three hooks. `SessionStart` primes from disk and injects the result.
`Stop` refreshes the index, runs `check` as advisory and `tally` as blocking,
capped at two blocks per session. `PreToolUse` on `Write` lists existing notes in
the target folder when a new note is created, without blocking.

## Context

The documentation is explicit that `CLAUDE.md` is context rather than enforced
configuration, and that anything which must happen at a fixed point should be a
hook. Every protocol rule that survives only as prose is a rule the model may
rationalise past under completion pressure — and "run the checks before
finishing" is precisely such a rule, since an unrun check is indistinguishable
from a passing one in a transcript.

## Options considered

For `Stop`: hard block on any failure, block on tally and warn on check, or warn
only. Hard block is the strongest guarantee but means an unrelated broken note
anywhere prevents every session from ending. Warn-only returns to relying on
self-report.

For `PreToolUse`: block note creation until an index note has been read, versus
inject context advisorily. Blocking was rejected on the grounds that it turns a
knowledge base into a permissions system and creates management overhead for
little gain.

## Chosen

Block on tally, warn on check. Advisory injection on Write. Active project
inferred from the working directory.

## Consequences

The two-block cap is both a safety property and a hole. A gate that can trap a
session gets deleted, taking its guarantee with it — but the third stop proceeds
regardless of state.

Hooks are written to never raise. A hook that crashes gets disabled, and then the
guarantee it provided disappears silently. Every failure path returns an empty
decision rather than an exception.

`SessionStart` fires with source `compact`, which is what closes the
context-loss problem: frozen artifacts are re-read rather than recalled.
