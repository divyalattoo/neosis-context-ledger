---
id: 20260808002455
type: decision
project: context-ledger
created: 2026-08-08T00:24:55
updated: 2026-08-08T00:24:55
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["retrieval weight tuning"]
not_valid_for: ["evaluating the embedding model itself"]
supersedes: null
retires: null
reinstates: null
topic: ranker-tuning
source: user
quote: "i would select option A with default values, let alone the 10 example, we drifted with just 2 examples"
session: cowork-20260808-design
enforced_by: tools/evaluator.py::run_cases
severity: advisory
---

# ADR-015 — Retrieval weights are tuned from recorded misses

## Decision

The scoring weights are tuned against an evaluation set built from real bundles
that missed something, recorded as they happen. The set ships empty. Weights are
changed through `brain.py weights --set` or `brain.py eval sweep --apply`, never
by editing scoring code.

## Context

The five weights were plausible starting values carried over from the original
design sketch. Nothing had ever been run where the correct answer was known, so
the ranker was the one component held to a lower standard than everything else in
the vault — an unexercised check, which section 6 of the protocol otherwise
refuses to accept.

The obvious fix is an evaluation set written up front. Ten cases were drafted from
questions asked during the design session and then discarded before use.

## Why the drafted set was discarded

A case set written in advance measures whether the ranker matches whoever wrote
the set. Passing it would have proven the weights suit the author's guesses about
future questions.

That is ADR-006 applied to this project's own tooling: an artifact validated for
one purpose, inherited as an oracle for another. The drafted cases were valid as
examples of session questions and were about to be used as ground truth for
production retrieval quality.

The point was made concretely during the session: two illustrative examples had
already pulled the framing of the entire project toward verification and away from
context building. Ten seeded evaluation cases would have anchored the ranker the
same way, permanently and invisibly.

## Chosen

Ship the measuring tool, not the measurements. `eval add` records a case at the
moment a real bundle misses; `eval run` scores the current weights; `eval sweep`
searches combinations and reports what scores best.

Metrics are recall and MRR reported separately rather than combined, because they
fail differently — a change that improves one while destroying the other is not an
improvement, and a single number would hide it.

## Consequences

Retrieval quality is unmeasured until enough real misses accumulate. That is
honest rather than convenient: an unmeasured ranker with the fact stated is safer
than a measured one whose measurements are fabricated.

`set_weights` rewrites individual lines in `config.yaml` rather than round-tripping
the file through a YAML parser, which would strip the comments explaining each key.

The sweep pins cosine at 1.0 and varies the rest relative to it, since scaling all
five by a constant produces an identical ranking.

> Ship the measuring tool, not the measurements. A benchmark you wrote to pass is
> not evidence.
