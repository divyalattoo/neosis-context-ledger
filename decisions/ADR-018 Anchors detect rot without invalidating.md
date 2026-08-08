---
id: 20260808214909
type: decision
project: context-ledger
created: 2026-08-08T21:49:09
updated: 2026-08-08T21:49:09
aliases: []
tags: []
up: "[[hub-context-ledger]]"
topic: artifact-rot-detection
source: user
quote: "A check recomputes the hash. Changed - the decision is flagged anchor-drifted and loses its settled status"
session: cowork-20260808-design
supersedes: null
retires: null
reinstates: null
valid_for: ["decisions resting on specific code"]
not_valid_for: ["decisions about process or policy with no code target"]
anchor: []
enforced_by: tools/provenance.py::check_anchors
severity: advisory
---

# ADR-018 — Anchors detect rot without invalidating

## Decision

A frozen artifact may declare `anchor` entries naming the code it rests on, each
with a recorded hash. A check recomputes them. A changed hash flags the note
`anchor-drifted`; a missing file or symbol flags it `anchor-missing`.

Neither state invalidates the note. It still loads, banner-first, saying the
ground moved and to verify before relying on it.

Refreshing a hash is an explicit, separate command.

## Context

Supersession handles a decision that someone consciously replaced. It does
nothing for a decision that quietly stopped being true because the code beneath
it changed and nobody connected the two. That is the more common form of rot,
because it requires no one to do anything.

## Why not auto-invalidate

Because drift establishes that the code changed, not that the claim is false. A
decision about how discounts are ordered may survive a refactor of the function
that implements them. Auto-invalidating would be the system inferring a
conclusion its evidence does not support — the same error as reporting a pass
from a run that never executed the module.

Banner-first costs almost nothing and preserves the distinction between "this
changed" and "this is wrong".

## Granularity and false positives

Three levels: whole file, which works everywhere; symbol, which needs a parser
and currently supports Python; and an explicit line range as the escape hatch.
File-level anchors drift more often, which is the trade the author makes.

Normalisation covers line endings and trailing whitespace only. A reformat will
register as drift. That false positive is accepted rather than engineered away:
reformatting a module is a reasonable moment to re-read the decisions resting on
it, and a formatter-insensitive hash would also suppress real changes.

`anchor-missing` reads louder than `anchor-drifted` because a vanished symbol is
much stronger evidence of rot than a changed one.

## Consequences

Refreshing is deliberately manual. If drift silently re-hashed itself, the signal
would erase itself the moment it fired — the same failure as a test that rewrites
its own expected output.

An anchor with no recorded hash reports as drifted rather than passing, so an
unfinished anchor cannot look like a satisfied one.
