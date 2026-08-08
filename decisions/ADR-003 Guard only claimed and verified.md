---
id: 20260808002430
type: decision
project: context-ledger
created: 2026-08-08T00:24:30
updated: 2026-08-08T00:24:30
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["task status transitions"]
not_valid_for: ["non-task state machines"]
supersedes: null
retires: null
reinstates: null
topic: transition-guarding
source: user
quote: "Option B looks regid dont it, i am giving up the llm ai advantage and reverting to a procedural code"
session: cowork-20260808-design
enforced_by: tools/brain.py::cmd_transition
severity: blocking
---

# ADR-003 — Guard only claimed and verified

## Decision

Before a task is first claimed, its status is plain markdown that anyone may edit.
Once it reaches `claimed` or `verified`, its status becomes CLI-only, including
transitions out of those states.

## Context

The obvious design routes every transition through a command. That was considered
and rejected as disproportionate: it converts a knowledge base into a permissions
system, and friction on routine operations is how guards get disabled.

The counter-consideration is that a guard placed only on entry to `claimed` leaves
the exit unguarded, which reproduces the original failure exactly — claim with
evidence, then hand-edit to blocked, and the completion claim disappears.

## Options considered

Full CLI control of all transitions. Guard entry to `claimed` only. Guard by
position: freeform before the first claim, CLI-only after.

## Chosen

Positional. The boundary sits where the incentive to misreport begins. Nobody
lies about having started work.

## Consequences

Two guarded operations rather than six, against a task list that is otherwise
ordinary markdown.

The model retains full judgement over whether work is complete — `claimed` is
entirely its call. What it cannot do is self-certify, which is a constraint on
authority rather than on reasoning.

Escaping a guarded state requires a reason, which makes a retreat from `claimed`
legible in the ledger rather than silent.
