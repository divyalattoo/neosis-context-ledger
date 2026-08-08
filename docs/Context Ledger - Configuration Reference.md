---
id: 20260808002445
type: documentation
project: context-ledger
created: 2026-08-08T00:24:45
updated: 2026-08-08T00:24:45
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Configuration Reference

All configuration lives in `.brain/config.yaml`, plus one environment variable.
There are no secrets; nothing here is sensitive.

## `.brain/config.yaml`

### `folders`

Names of the PARA directories. `projects` is the only one read by code — it is
how `active_project` infers the project from a working directory.

### `types`

The closed note-type vocabulary. `check` blocks on anything outside it. Adding a
type here without a corresponding decision note is how vocabularies rot; see
ADR-005.

### `task_statuses`

`pending`, `in_progress`, `claimed`, `verified`, `blocked`, `dropped`.

Note the absence of `done` and `deferred`. `done` is absent because the only
completion state is one a machine computes. `deferred` is absent because it is the
word used to launder a false completion in the originating incident; `blocked`
with a required reason covers the legitimate case.

### `freeform_statuses`

Statuses a task may hold before it has ever been claimed — `pending` and
`in_progress`. Used by `check` to distinguish a stale note from a contradicting
one.

### `guarded_from`

States a task cannot leave without a reason: `claimed`, `verified`.

### `verification_levels`

L0 through L4 with their meanings, plus `none` for exploratory work.

### `needs_approval_at_or_above`

Default `L3`. Targets at or above this require a recorded user approval before
`tally` will write `verified`. Lowering it to L2 would mean approving routine
work; raising it to L4 means trusting automated conformance checks, which ADR-004
argues against.

### `log_outcomes`

`pass`, `fail`, `error`, `inconclusive`. The fourth exists because the parity
agent in the originating incident had only pass and fail available and so reported
a meaningless run as a pass.

### `check.exclude_from_retrieval`

Types excluded from embedding and similarity search. Currently `log`. See ADR-010.

### `check.stale_design_days`

Reserved. A design untouched for this long is a promotion candidate to blueprint.
Not currently enforced.

### `retrieval.weights`

| Key | Default | Effect of raising it |
|-----|---------|----------------------|
| `cosine` | 1.0 | More literal semantic matching |
| `hop` | 0.5 | Pulls in more structurally connected notes regardless of wording |
| `recency` | 0.2 | Favours recently edited notes; 120-day half life |
| `project` | 0.4 | Same-project notes outrank equally similar ones elsewhere |
| `hub` | 0.3 | Hubs and index notes surface more readily |

> These are starting values. Change them with `brain.py weights --set hop=0.7`,
> or let `brain.py eval sweep` search for better ones against recorded cases.
> Editing scoring code to change ranking behaviour is a change-discipline
> violation — the weights are the intended surface.

### `retrieval.k`, `hops`, `limit`, `char_budget`

Seed chunks taken from the vector search; graph expansion depth; retrieved notes
per bundle above the unconditional set; character budget before truncation.

## Environment

| Variable | Required | Purpose |
|----------|----------|---------|
| `BRAIN_VAULT` | Only in linked mode | Absolute path to the central vault. Takes precedence over directory walking, so a repository that opted into a shared vault cannot silently fall back to a local one. Written into `.claude/settings.json` by the installer |

## What is deliberately not configurable

The set of guarded transitions, the requirement that evidence exist and be
non-empty, the fact that only `tally` writes `verified`, and the unconditional
inclusion of frozen artifacts.

Making these configurable would make them negotiable, and a constraint that can be
turned off under pressure is not a constraint. See CLAUDE.md section 6.
