---
id: 20260808002459
type: documentation
project: context-ledger
created: 2026-08-08T00:24:59
updated: 2026-08-08T00:24:59
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Retrieval for Agents — Tradeoffs and In Practice

# Tradeoffs

| Aspect | Detail |
|--------|--------|
| Advantage | A session reaches subject fluency in one command instead of reconstructing it from whatever entered the window |
| Advantage | The same question returns the same context, so sessions stop diverging on the same material |
| Advantage | Structural relationships surface notes that share no vocabulary with the question |
| Advantage | Constraints cannot be dropped by a threshold, so drift has one fewer route in |
| Limitation | Retrieval quality is unmeasured until real misses are recorded; the weights are starting values |
| Limitation | Unconditional loading grows with the number of frozen artifacts, independent of the question |
| Limitation | Chunking at heading boundaries assumes notes are structured; a wall of prose produces one undifferentiated chunk |
| Limitation | The graph only knows relationships someone wrote down |
| When to use | A subject you return to repeatedly, where orientation is expensive and consistency matters |
| When not to use | One-off questions, or material you will read once |

## The Cost That Shows Up Later

Unconditional loading is the design's strongest idea and its clearest scaling
limit. A project that accumulates thirty blueprints puts all thirty into every
bundle regardless of the question, and eventually pushes against the character
budget with material the question never needed.

That is a real constraint, and the right response is usually not to start ranking
them. It is that thirty binding constraints on one project is itself the problem —
a signal to consolidate or supersede. The mechanism surfacing an organisational
problem is better than the mechanism quietly hiding it, which is what ranking them
would do.

# Compared To

| | Similarity only | Graph only | Hybrid |
|---|---|---|---|
| Finds notes phrased like the question | Yes | No | Yes |
| Finds structurally related notes | No | Yes | Yes |
| Needs an entry point | No | Yes | No |
| Cost per query | One matrix multiply | Many file reads for an agent | One multiply plus a BFS |
| Fails when | Vocabulary differs from the notes | No obvious starting note | Links are missing or wrong |

| | Flat matrix | Vector database |
|---|---|---|
| Latency under 10k chunks | Milliseconds | Milliseconds |
| Operational surface | One file | A service or index to maintain |
| Staleness failure modes | Content hash mismatch | Index drift, plus the above |
| Worth it at | Personal scale | When a measurement says so |

# In Practice

## Reading a Bundle Properly

Read the manifest before the notes. It answers a question the notes cannot: is
this thin because the vault is thin, or because the ranker buried the answer?

The **ranked but not included** line is what distinguishes them. If plausible
candidates were sitting just below the cut, the ranker is the problem and a weight
adjustment may fix it. If nothing was close, the vault is missing the material and
no amount of tuning will produce it.

> A bundle that does not contain the answer is a retrieval result, not permission
> to improvise. It is also a fact about your vault worth acting on.

## Retrieve Again When the Subject Shifts

A bundle answers the question it was given. Carrying one across a topic change is
how a session drifts back onto recall without noticing — the earlier context is
still present, still plausible, and no longer about what is being discussed.

The habit is cheap: a new subject means a new retrieval.

## Tuning From Evidence

The weights ship as plausible starting values. Nothing has demonstrated they are
good ones.

The disciplined path is to record a case whenever a bundle misses something you
expected, then score weight changes against the accumulated set:

```bash
brain.py eval add "why did we reject the shared cache" --expect dec-caching
brain.py eval run
brain.py eval sweep --apply
```

The case set ships empty deliberately, and this is the part worth internalising:

> A benchmark written in advance measures whether the ranker matches whoever wrote
> the benchmark. Passing it proves agreement with the author's imagination.

Ten seeded cases were drafted during construction and discarded before use for
exactly that reason. The evidence for how strong the effect is was immediate — two
illustrative examples had already pulled the entire framing of the project toward
one half of it. Ten seeded cases would have anchored the ranker the same way,
permanently, and invisibly.

The same logic explains why a single recorded case is not enough to tune on. With
one case, a sweep will happily recommend zeroing whichever term happens to
outrank the target — which is overfitting, correctly identified only because you
can see it happening on one row.

## Changing Weights, Not Code

Ranking behaviour is adjusted through configuration. Editing the scoring function
to change what comes back leaves no record of what was changed or why, and the
next person to read the code inherits a magic number.

A weight change deserves a note explaining what prompted it. Otherwise the tuning
is unreproducible, which defeats the purpose of a repeatable memory.

# Open Threads

Whether chunking at heading boundaries is right for note types that are not
structured that way — an unstructured note currently produces one large chunk that
dilutes its own signal.

Whether a reranking pass over the top candidates would help enough to justify the
latency and the second model.

Whether hop distance should be weighted by edge kind. An `up` edge is structural,
a shared tag is associative, and treating them identically is a simplification
nobody has tested.

Whether the recency half-life is right, or whether decay should differ by note
type — a decision arguably should not decay at all, while a working note probably
should.

Whether the ten-thousand-chunk brute-force ceiling holds. It is a calculation.

See: [[Context Retrieval for Agents - Why This Exists]]
[[Context Retrieval for Agents - Mental Model and Mechanism]]
[[Context Retrieval for Agents - The Details That Matter]]
[[Verification-Gated Agent Work - Index]]
