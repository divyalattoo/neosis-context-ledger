---
id: YYYYMMDDHHMMSS
type: decision
project: <project-key>
created: YYYY-MM-DDTHH:MM:SS
updated: YYYY-MM-DDTHH:MM:SS
aliases: []
tags: []
up: "[[<project-hub>]]"

# The axis this decision is about. Two live decisions sharing a topic with no
# supersedes edge between them is a blocking error — the system refuses to
# choose. Topics are the only thing that makes that check possible.
topic: <slug>

# Where this came from. Nothing loads as binding without it.
#   user     — the user said it. Requires `quote` and `session`.
#   document — it comes from a spec, contract or upstream artifact. Requires `cite`.
#   derived  — inferred. Loads labelled a working assumption and never binds.
source: derived

# Verbatim, for source: user. Checked against the user's own turns in that
# session's transcript. Quoting the assistant back as the user fails the check.
quote:
session:
cite:

# Lifecycle. Explicit edges only — never recency, because two decisions can
# share a topic and be orthogonal.
supersedes: null      # ids this replaces
retires: null         # ids that no longer apply, with no replacement
reinstates: null      # id whose rule this restores; restate the rule in full below

valid_for: []
not_valid_for: []

# Code this decision rests on. A changed hash does not invalidate the claim —
# it establishes that the ground moved. Refresh with: brain.py anchor <note> --update
anchor: []
#  - path: src/engine/discount.py
#    symbol: apply_discount       # optional; Python only
#    lines: "40-70"               # optional alternative to symbol
#    sha:                         # brain.py anchor <note> --update

enforced_by: null      # optional: path::function, checklist, or review gate
severity: null         # blocking | advisory — only when enforced_by is set
---

# <Decision>

## Decision

State it as a property that must hold, not as a ban on a specific symbol.
A rule scoped to one instance will be satisfied literally and evaded elsewhere.

## Why

## What this rules out

List prohibited patterns, not just prohibited names.

## What changed since the last version

Only for a note that supersedes or reinstates. Say what the previous rule got
wrong, so the chain carries reasoning rather than just ordering.

## Escalation

What to do when this decision blocks legitimate work.
