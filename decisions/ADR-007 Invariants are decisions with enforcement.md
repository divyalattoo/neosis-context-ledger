---
id: 20260808002434
type: decision
project: context-ledger
created: 2026-08-08T00:24:34
updated: 2026-08-08T00:24:34
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["rules that carry a mechanical check"]
not_valid_for: ["one-off project choices with no check"]
supersedes: null
retires: null
reinstates: null
topic: rule-enforcement-modelling
source: user
quote: "invariant is such a incident specific add, i find it odd."
session: cowork-20260808-design
enforced_by: tools/brain.py::cmd_check
severity: blocking
---

# ADR-007 — Invariants are decisions with enforcement

## Decision

No `invariant` note type. A rule that carries a mechanical check is a `decision`
with an optional `enforced_by` and `severity`. The check runner harvests every
decision with a non-null `enforced_by` and fails closed when the checker cannot be
resolved.

## Context

A dedicated `invariant` type was drafted, with fields `protects`, `sole_writer`
and `enforced_by`. It was rejected for two reasons.

It was the only type that was not a kind of document. Every other type describes
what a note is; this one described a rule with executable semantics attached.

Its schema was software-shaped — `sole_writer: publish()` assumes a code
repository — in a vault also used for consulting and product work.

On inspection the distinguishing property was not category but whether a check
existed, and that is a field rather than a type. The existing definition of
`decision` as covering "operational or pattern-level decisions" already included
it, and priming already loads all frozen decisions unconditionally, so the
argument from special loading also failed.

## Consequences

The type list stays at ten.

`enforced_by` need not point at code. For non-software decisions it can name a
checklist or a review gate, which keeps the field honest across domains.

Fail-closed is deliberate. If a decision names a checker that no longer exists,
`check` errors rather than skipping — otherwise deleting the checker becomes
another route around the gate, which is the exact pattern this system was built
after observing.
