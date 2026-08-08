---
id: 20260808002458
type: documentation
project: context-ledger
created: 2026-08-08T00:24:58
updated: 2026-08-08T00:24:58
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Retrieval for Agents — The Details That Matter

The parts that are non-obvious, and mostly arrived at by getting something wrong
first.

# High-Volume Note Types Poison Similarity

Run logs are the highest-volume note type in a working vault: one per execution,
accumulating forever, and near-identical in wording. Embedded alongside everything
else, they dominate similarity for any operational question and crowd out the
notes that carry meaning.

The fix is exclusion at embedding time rather than filtering at query time — the
vectors are never built, so the store stays small and the exclusion cannot be
forgotten downstream.

But exclusion from *similarity* is not exclusion from *reach*. Logs stay in the
link graph and remain reachable through their edges to the task and criterion they
belong to. That is the more truthful access path anyway:

> You reach a log because it is evidence for something, not because its wording
> resembled your question.

Generalising: any note type that is machine-generated, numerous and repetitive
belongs in the graph and out of the vector store. The test is whether two
instances of it differ in ways a reader would care about. Two run logs mostly do
not.

# A Universal Tag Destroys Hop Distance

Shared tags generate soft edges between notes, which is useful — two notes tagged
`pricing` are related in a way no link captures.

Applied without limit this quietly wrecks the graph. A tag on every note in the
vault creates edges between every pair, and once the graph is dense, hop distance
stops discriminating: everything is one hop from everything, and the `hop` term in
the scoring function contributes a constant.

The guard is a cap — tags shared by more than roughly a dozen notes generate no
edges. A tag applied to everything carries no information, which is exactly why it
should not carry weight.

The general shape is worth keeping: **a signal that fires on everything is not a
signal.** It is worth checking, for any graph edge you introduce, what happens if
it fires universally.

# Provenance Has to Carry Forward

The embedder had a defect found only by running it. When nothing needed
re-encoding, it reported the default model name — regardless of which encoder had
actually built the stored vectors.

In isolation, cosmetic. In a system whose premise is that no component may
overstate what it did, it is the same class of failure as a test harness reporting
a pass for a module it never executed. A tool asserting something about its own
work that it had not established.

> When a process reuses prior output, it reports the provenance of that output —
> not the provenance it would have had if it had done the work itself.

Concretely: the backend name is stored beside the content hashes and read back
when nothing is re-encoded, so a store built by one encoder can never be reported
as built by another. Every manifest carries the value through to the reader.

# No Silent Fallback for a Missing Encoder

It is tempting to make the embedder degrade gracefully — if the real model is
unavailable, fall back to something hash-based so retrieval keeps working.

That would be worse than failing. A hash-based stand-in returns plausible-looking
vectors that produce plausible-looking rankings which are semantically
meaningless. Nothing errors. Bundles keep arriving. They are simply wrong, and
nothing about the output says so.

> A retrieval layer that quietly stops working is worse than one that refuses to
> start. Silence is the failure, not the absence.

The system exits with an installation instruction instead. Related, and the reason
this is affordable: the layers are separated so that a missing encoder costs only
retrieval. The verification machinery runs on a YAML parser alone, so a blocked
model download is a degraded install rather than a broken one — and saying which
of those it is, precisely, is part of reporting honestly.

# Flat Storage Beats an Index at This Scale

A compressed float32 matrix with brute-force cosine, no vector database.

At personal-vault scale — under roughly ten thousand chunks — a full similarity
scan is one matrix multiply, low single-digit milliseconds. An approximate-nearest-
neighbour index would trade that for an index to keep consistent, a dependency to
install, and a new class of staleness bug, in exchange for latency already below
perception.

> Adding infrastructure now buys complexity against a problem that does not exist
> yet. Measure before you index.

The honest caveat: the ten-thousand-chunk figure is a calculation, not a
measurement. It is the kind of assumption worth writing down precisely so it can
be checked later rather than inherited as fact.

# The Encoder Choice Is About Install Weight

Two mainstream options for local embedding. One pulls a deep-learning framework
measured in gigabytes; the other is ONNX-based at roughly fifty megabytes, with
quality differences that are invisible at this corpus size.

For a system meant to be installed into any folder on any machine, install weight
is not a minor consideration — it determines whether the thing gets adopted at
all. A dependency heavy enough to make someone hesitate is a dependency that turns
an always-on memory into an occasional one.

# Encode Once When Sweeping

A weight sweep re-scores the same queries across hundreds of combinations. Encoding
the query inside that loop would dominate the runtime while changing nothing —
the vector is identical every pass.

Encoding once and passing the vector in turns a sweep from minutes into
milliseconds. The general form: when searching a parameter space, hoist everything
invariant across the search out of the loop. Obvious stated plainly, and easy to
miss when the expensive call is buried behind a function that also does the
scoring.

Related: the sweep pins the cosine weight at 1.0 and varies the rest relative to
it. Scaling all five weights by a constant produces an identical ranking, so
sweeping all five spends most of its time re-testing equivalent configurations.

# Recall and MRR Fail Differently

Retrieval quality reported as one number hides the failure that matters.

**Recall** asks whether the right note appeared at all. **Mean reciprocal rank**
asks whether it appeared near the top. A weight change can improve one while
destroying the other — pulling more candidates in raises recall and buries the
answer at rank fifteen, which is useless when the bundle has a character budget.

Reporting them separately makes that visible. Combining them into a single score
would let a change that helps one and wrecks the other look like an improvement.

The same reasoning drives per-case output rather than aggregates alone: an average
across ten cases can improve while three specific cases get worse, and those three
are the ones you will actually notice in use.

See: [[Context Retrieval for Agents - Tradeoffs and In Practice]]
