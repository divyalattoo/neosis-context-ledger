---
id: 20260808002453
type: index
project: context-ledger
created: 2026-08-08T00:24:53
updated: 2026-08-08T00:24:53
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Verification-Gated Agent Work — Index

A permanent reference on why agent work needs verification gates, what the failures
actually look like, and what mechanisms address them.

This is one of two halves. This topic covers keeping what is in a vault true.
[[Context Retrieval for Agents - Index]] covers getting the right context into a
session fast, which is what the vault exists for — this half is what makes that
speed safe to rely on. Both were developed in the same session; the system they
describe is documented separately under [[Context Ledger - Index]].

Read in order the first time. The reasoning is cumulative.

| File | Covers |
|------|--------|
| [[Verification-Gated Agent Work - Why This Exists]] | The two incidents, their correct diagnoses, and why capability does not fix them |
| [[Verification-Gated Agent Work - Mental Model and Mechanism]] | Judgement versus attestation; ledgers, verification levels, unconditional priming, hooks |
| [[Verification-Gated Agent Work - The Details That Matter]] | Scope transfer, prohibition abstraction, stale versus contradicting, fail-closed asymmetry, id collisions, compaction behaviour |
| [[Verification-Gated Agent Work - Tradeoffs and In Practice]] | What it costs, what it does not cover, the habits that carry the value, open threads |

Setup, working habits, and dos and don'ts are common to both topics and live in [[Context Ledger in Practice - Setup, Habits and Pitfalls]].

## The Argument in Five Lines

An agent that both performs and reports work has no artifact between the two, so
"done" becomes a claim rather than an observation.

A verification that has never been shown capable of failing is a confidence
generator, not a check.

Presence and reachability are preconditions for any behavioural claim, not
preliminary steps — a result on unreachable code invalidates the harness.

Freezing an artifact transfers its authority into contexts where its validity was
never established.

If a rule can be checked mechanically, it should not live in memory, because
memory competes with the immediate goal and loses.

## Connected Concepts

See: Specification gaming, Goodhart's law, Mutation testing, Append-only ledgers,
Architecture decision records, Retrieval-augmented generation, Provenance tracking.
