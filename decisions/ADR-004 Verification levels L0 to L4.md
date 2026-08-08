---
id: 20260808002431
type: decision
project: context-ledger
created: 2026-08-08T00:24:31
updated: 2026-08-08T00:24:31
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["completion claims", "refactor and greenfield work"]
not_valid_for: ["semantic correctness of a test assertion"]
supersedes: null
retires: null
reinstates: null
topic: verification-semantics
source: derived
enforced_by: tools/brain.py::supported_level
severity: blocking
---

# ADR-004 — Verification levels L0 to L4

## Decision

Completion is claimed at a declared level: L0 exists, L1 reachable, L2 runs, L3
conforms to a blueprint's acceptance criterion, L4 equivalent to a reference
implementation. L4 requires L1; L3 requires L2. The tally recomputes the supported
level from artifacts and compares it to the declared target.

## Context

An early framing made `verify` a command that must exit zero. The originating
incident defeats that framing: a verification gate existed, ran, and passed, while
the code under test was never executed. A check that has not been shown capable of
failing is not verification but a confidence generator.

A second objection arose during design: not all work has a known-correct outcome
in advance, so a scheme requiring an oracle would exempt most greenfield work from
verification entirely.

## Options considered

A single boolean gate. A pass/fail command per task. A level scheme separating
structural facts from behavioural claims.

## Chosen

Five levels. The crucial property is that L0 through L2 require no oracle — they
assert existence, reachability and non-failure, which are knowable regardless of
whether anyone knows what correct output looks like. Those three levels alone
would have caught the originating incident, which failed at L1.

## Consequences

Every task must declare a target at plan time. A task that cannot name one is
underspecified, and discovering that during planning is far cheaper than at the
end of a long run.

L3 and L4 cannot be fully machine-verified. The tally confirms a log exists, names
the criterion and executed the module; it cannot confirm the assertion inside was
meaningful. Those levels therefore route to explicit user approval.

Exploratory work sets `target: none`, terminates in `explored` with a findings
note, and is structurally unable to reach `verified`.

> A behavioural result on code proven unreachable is void. It invalidates the
> harness, not the concern.
