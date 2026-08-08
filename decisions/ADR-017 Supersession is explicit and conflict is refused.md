---
id: 20260808214908
type: decision
project: context-ledger
created: 2026-08-08T21:49:08
updated: 2026-08-08T21:49:08
aliases: []
tags: []
up: "[[hub-context-ledger]]"
topic: artifact-lifecycle
source: user
quote: "Not latest on topic wins - two decisions can share a topic and be orthogonal"
session: cowork-20260808-design
supersedes: null
retires: null
reinstates: null
valid_for: ["decision and blueprint lifecycle"]
not_valid_for: ["task state, which uses the ledger"]
anchor: []
enforced_by: tools/brain.py::cmd_check
severity: blocking
---

# ADR-017 — Supersession is explicit and conflict is refused

## Decision

A frozen artifact is live unless another artifact explicitly declares
`supersedes` or `retires` against it. Live status is derived on every read,
never stored, and never inferred from recency.

Two live decisions sharing a `topic` with no supersession edge between them is a
blocking error. The system reports the conflict and refuses to resolve it.

`retires` ends a rule with no replacement. `reinstates` records a revert, and the
reinstating note restates the rule in full.

## Context

`supersedes` existed in the schema from the beginning and was never read by any
code. Every version of a decision loaded, all of them at once, contradicting each
other — and the documentation for the host tool is explicit that when two
instructions conflict, one gets picked arbitrarily.

The concrete case: a pipeline scope decision revised three times over months as
situations were encountered. Monthly scope, then daily with no rollup, then daily
with rollup. All three loaded. Nothing indicated which was current.

## Why not "latest on topic wins"

Because two decisions can share a topic and be orthogonal — one about scope, one
about data-quality severity — and recency would silently kill a live one. The
edge has to be declared by whoever knows the two are related.

## Why conflict is refused rather than resolved

Detection is mechanical; resolution is judgement. The same reasoning as the
verification tally: the system can establish that two claims are inconsistent, and
has no basis for choosing between them. Choosing would be the machine exercising
authority it does not have.

## Consequences

`topic` becomes load-bearing. A mis-assigned topic silently disables the check for
that pair, which is a real residual hole and is stated rather than papered over.
An embedding-similarity signal for probably-related decisions is available as an
advisory backstop, never as grounds for inferring an edge.

Cycles are detected explicitly rather than falling out of the live computation.
An early implementation reported a merely-superseded note as being on a cycle,
which is a false accusation of the type ADR-002 already warns about.

A revert restates the rule in full rather than pointing back at the old note.
The live rule has to be readable in one place, not assembled by chasing pointers.
