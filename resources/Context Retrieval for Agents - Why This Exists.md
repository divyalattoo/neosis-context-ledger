---
id: 20260808002456
type: documentation
project: context-ledger
created: 2026-08-08T00:24:56
updated: 2026-08-08T00:24:56
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Retrieval for Agents — Why This Exists

> A person earns working knowledge of a subject over years. A model can absorb the
> same material in seconds and begins every session with none of it.

# The Asymmetry Worth Exploiting

Consider what a senior engineer brings to a codebase after three years. Not
memorised files — a compressed map of what exists, what was tried and abandoned,
which parts are load-bearing, and which questions have already been settled. That
map is why they answer in seconds what a newcomer needs a week to reconstruct.

A model reads faster than any human and builds that map in seconds. Then the
session ends and the map is gone. Next session it starts from nothing, and
whatever it reconstructs comes from whatever happened to enter the context window
— which is to say, from an accident.

The opportunity is not "search my notes." It is that the expensive part of
expertise — accumulated orientation — can be **loaded rather than earned**, if the
knowledge sits on disk in a form that loads fast and loads the same way twice.

# Why Repeatability Is the Binding Requirement

The instinctive goal is relevance: return the notes most related to the question.
That is necessary and insufficient, and the insufficiency is what makes agent
retrieval different from ordinary search.

A human searching their own notes carries continuity between searches. They
remember what they found yesterday, so a slightly different result set today is
harmless — they notice the difference and reconcile it. An agent has no such
continuity. Each session's understanding is constructed entirely from what
retrieval returned, so **variation in retrieval becomes variation in belief.**

That is the mechanism behind three failures that look unrelated:

**Sessions diverge.** Two sessions asking similar questions get different context
and reach different conclusions, neither aware the other existed.

**Settled questions reopen.** The decision exists on disk. This session's phrasing
did not resemble it. It never loaded, so the question gets re-answered from
scratch, and the new answer contradicts the old one silently.

**Work gets rebuilt.** The thing exists. Nothing surfaced it. Building it again
looks, from inside the session, exactly like building it for the first time.

> Variation in what is retrieved becomes variation in what is believed. For an
> agent, an inconsistent memory is worse than a small one.

So the target is not the best possible result set. It is **the same result set,
for the same question, against the same vault, with a record of what was included
and why.** Relevance is a component of that; it is not the goal.

# Why Ordinary RAG Is Not Quite the Shape

The standard retrieval-augmented pattern — embed the query, return the top-k
chunks, stuff them into context — is built for question answering over a corpus
the reader has no relationship with. Two of its assumptions break here.

**It assumes every document is equally optional.** In a working vault some notes
are not optional. A frozen architectural decision governs the work whether or not
the current question resembles it. Ranking it against everything else means a
threshold can drop it, and the session proceeds without a constraint it was
supposed to respect. Nothing looks broken.

**It assumes similarity is the only relationship.** Notes in a vault are
explicitly linked — a task points at the blueprint it derives from, a log points
at the run it records. A note two hops from a semantic match is frequently the
one you actually needed, and no embedding will tell you that, because the
relationship is structural rather than lexical.

Both gaps have the same fix: treat similarity as an entry point rather than as the
answer, and let explicit structure decide what travels with it.

# Why the Graph Cannot Be Walked Directly

An obvious alternative is skipping embeddings entirely and having the agent follow
links. In practice this fails on cost.

A wikilink in a note body is just text. Resolving it means a filename search, then
a file read — per link. Three hops is a dozen tool calls, and an agent under any
time pressure gives up early or guesses at what it would have found. The
traversal that looks cheap on paper is the most expensive thing in the session.

Resolving every link to a stable identifier once, ahead of time, turns traversal
into a single read of one file. That is the entire justification for the graph
index: not analysis, just making structure affordable to use.

# What Follows

Three commitments come out of this, and everything mechanical follows from them.

Retrieval finds an entry point by similarity and expands along explicit structure,
because the two answer different questions and neither is sufficient alone.

Constraints load unconditionally, because anything a relevance score can drop will
eventually be dropped, and the failure is silent.

Every assembled context states what it contains and why, because a retrieval you
cannot audit is a claim about what the model saw rather than a record of it.

See: [[Context Retrieval for Agents - Mental Model and Mechanism]]
[[Verification-Gated Agent Work - Index]]
