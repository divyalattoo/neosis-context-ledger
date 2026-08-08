---
id: 20260808002446
type: documentation
project: context-ledger
created: 2026-08-08T00:24:46
updated: 2026-08-08T00:24:46
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Verification Strategy

There is no automated test suite. The system was verified by execution against
purpose-built fixture vaults, with each guard exercised against a state it was
supposed to reject before being trusted.

That approach follows from the system's own premise: a check that has never been
shown to fail has not been verified.

## Method

A fixture vault was constructed containing deliberately invalid notes and task
items, then each command was run against it and its output compared to the
expected refusal.

## What was exercised

### Schema validation

Notes with a missing `target`, a hand-written `claimed` status with no ledger
entry, non-ISO timestamps, duplicate ids, and a blueprint without `acceptance`
were each rejected with a specific message. A clean vault produced `check: clean`
with exit 0.

### Guarded transitions

| Attempt | Result |
|---------|--------|
| `claim` with no evidence | refused |
| `claim` with a nonexistent path | refused, path named |
| `claim` with an empty file | refused, emptiness named |
| `claim` with a real artifact | accepted |
| `transition <task> verified` | refused — tally only |
| leaving `claimed` with no reason | refused |
| re-claiming a claimed task | refused |

### The originating incident, reproduced

A task claiming L4, with an evidence file present and non-empty, and a parity log
recording `outcome: pass`. The tally reported:

```
OVERCLAIMED (1)
  20260801110000-01  claims L4, artifacts support L0
      L1 fails: no log lists 'src/engine/discount.py' in 'covered'
      — the runs never executed it
```

The full sequence was then run through to completion: correcting the log to cover
both the target and the reference produced L4 support, which routed to *needs user
approval*; recording approval produced `verified`, written by tally; and a
subsequent retreat from `verified` was refused without a reason and accepted with
one. The resulting four-line ledger is reproduced in [[Context Ledger - Data Model]].

### Retrieval

Incremental embedding was confirmed at 13 chunks encoded, 0 on an unchanged
re-run, 3 after editing one note. A log note containing the exact query terms did
not surface in ranked results while its graph edges remained intact. Bundles
included the unconditional set with the manifest labelling it as such.

### Hooks

`SessionStart` was driven with `source: compact` and returned the frozen artifacts
with their `not_valid_for` scopes. With no active project it failed loudly rather
than guessing. `PreToolUse` listed existing notes for a new `.md` and stayed
silent for a `.py`. `Stop` blocked on a failing tally, and the block cap was
confirmed by forcing three consecutive failing stops: block, block, advisory.

### Installation

Clean standalone install, linked install across two repositories sharing one
vault, re-run idempotence with 22 files preserved and none overwritten, and
installation from the packaged archive as a user would receive it.

## Defects found by execution

Three, each of the class the system exists to catch.

| Defect | Why it matters |
|--------|----------------|
| The embedder reported the default model name when nothing had been re-embedded, regardless of which encoder built the store | A tool misreporting its own provenance |
| `check` described a merely-stale rendered status as hand-editing | A false accusation trains the reader to ignore the warning |
| The installer issued colliding ids for notes created in the same second, then again across separate runs in the same second | Exactly the risk identified when second-granular ids were chosen, ADR-001 |

None of the three would have been found by reasoning about the code.

## What remains unverified

**The `fastembed` encoder itself.** The model download is blocked by the
development proxy, so the encode call has never run here. All surrounding
plumbing was exercised with a deterministic stub encoder. In this system's own
vocabulary that is L2 on the pipeline and L0 on the backend. The first `embed` on
a networked machine is the real test.

**Retrieval quality.** No relevance evaluation was performed. The scoring weights
are untested starting values.

**Long-horizon behaviour.** Everything was verified on vaults of fewer than ten
notes. Nothing is known about behaviour at hundreds of notes or thousands of
ledger entries.

## Adding verification

Future work should be planned into the task note with declared target levels, and
the run artifacts should be recorded as `log` notes so `tally` can compute against
them. The system was built before its own ledger existed, which is a gap noted
honestly in [[tasks-context-ledger]] rather than papered over.
