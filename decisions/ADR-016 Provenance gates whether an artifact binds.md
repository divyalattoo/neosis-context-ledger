---
id: 20260808214907
type: decision
project: context-ledger
created: 2026-08-08T21:49:07
updated: 2026-08-08T21:49:07
aliases: []
tags: []
up: "[[hub-context-ledger]]"
topic: artifact-provenance
source: user
quote: "It doesnt fix provenance. Todays damage came from a memory recording my inference as a decision."
session: cowork-20260808-design
supersedes: null
retires: null
reinstates: null
valid_for: ["frozen artifacts: decision, design, blueprint"]
not_valid_for: ["task items", "log notes"]
anchor: []
enforced_by: tools/brain.py::cmd_check
severity: blocking
---

# ADR-016 — Provenance gates whether an artifact binds

## Decision

Every frozen artifact declares `source: user | document | derived`.

Only `user` and `document` load as binding. `derived` loads in a separate,
clearly demarcated section labelled a working assumption, and may not be cited
as a basis. A note with no `source` is treated as `derived`.

`source: user` requires a verbatim `quote` and the `session` it came from. The
quote is checked against the user's own turns in that session's transcript.
`source: document` requires a `cite`.

A `derived` note may not supersede or retire a `user`- or `document`-sourced one.

## Context

The system already had `valid_for` and `not_valid_for` — scope — but nothing
recording where an artifact came from. The observed damage was an agent's own
inference written down as a `decision`, which then loaded unconditionally every
session and read as settled.

That is strictly worse than the same inference stated in conversation. A wrong
sentence in a session dies with the session. A wrong decision note binds
harder over time, because ADR-006 already established that frozen artifacts read
as settled and suppress re-examination.

## Options considered

A trust flag on the note. A separate note type for assumptions. Provenance as a
field, with binding derived from it.

A flag is self-attested and adds nothing. A separate type multiplies the
vocabulary ADR-005 deliberately closed, and would still let an agent pick the
authoritative one. Deriving binding from a checkable field is the only version
where the claim can fail.

## Why the quote is checked against user turns only

Searching the whole transcript would let an agent quote its own earlier sentence
back as though the user had said it — the same failure in better clothes. The
matcher reads only user-authored messages.

Three outcomes, using the vocabulary already in use: found, `not_found` when the
transcript is readable and the string is absent, and `unverifiable` when no
transcript is reachable. `not_found` blocks — a decision claiming the user's
authority with words they demonstrably never said is the worst object this vault
can contain, because it is wrong and wearing their name. `unverifiable` is
advisory: a vault cloned to another machine has no local transcripts, and absence
of evidence is not evidence of fabrication.

## Consequences

The fifteen decision records written before this existed all became working
assumptions the moment the check landed. Six were backfilled to `user` with the
quotes behind them; nine remain `derived`, correctly, because they were inferred
from discussion rather than stated.

Missing `source` is advisory rather than blocking, because the consequence is
already stronger than a warning — the note does not bind. Blocking would only
discourage writing the note down.

The residual hole: a quote can be verified as present in a user turn without
being verified as *meaning* what the note claims. Provenance establishes
authorship, not interpretation.

> A wrong sentence in a session dies with the session. A wrong decision note
> binds harder every time it loads.
