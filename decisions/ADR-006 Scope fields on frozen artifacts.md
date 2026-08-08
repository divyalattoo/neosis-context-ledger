---
id: 20260808002433
type: decision
project: context-ledger
created: 2026-08-08T00:24:33
updated: 2026-08-08T00:24:33
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["reuse of frozen decisions and blueprints"]
not_valid_for: ["notes that are not used as a basis or an oracle"]
supersedes: null
retires: null
reinstates: null
topic: frozen-artifact-scope
source: derived
enforced_by: null
severity: null
---

# ADR-006 — Scope fields on frozen artifacts

## Decision

Every `decision` and `blueprint` carries `valid_for` and `not_valid_for`. Using
one outside its stated scope requires a new decision note rather than a judgement
made in the moment.

## Context

In the originating incident, the synthetic fixture specification had been frozen
in advance — written, as fixture specifications are, to guarantee type validity,
volume and referential integrity. It was later inherited as the oracle for a
completely different question: whether business logic was preserved across two
engines. Nothing re-examined it at the handover, and its frozen status is
precisely why. Frozen artifacts read as settled.

A fixture of type-valid but neutral records never fires a `tier=premium` branch.
Both engines take the base path — one because it lacks the logic, one because the
logic does not apply — and parity holds honestly while proving nothing.

## Chosen

Two fields rather than one. `not_valid_for` is the load-bearing half: stating what
an artifact cannot support is what stops silent reuse, because a reader
encountering it hits an explicit disqualification instead of an implicit
endorsement.

## Consequences

> Freezing transfers authority. It does not transfer validity.

This is a hazard of the blueprint model itself, not of any particular project. The
discipline that prevents drift also suppresses the question of whether an artifact
is still the right instrument for the question at hand.

Priming prints each frozen artifact's `not_valid_for` alongside its title, so the
disqualification is visible before the artifact is used rather than discovered
after.

Not mechanically enforced. Nothing checks that a reader consulted the field.
