---
id: 20260808002454
type: index
project: context-ledger
created: 2026-08-08T00:24:54
updated: 2026-08-08T00:24:54
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Index

A verification-gated knowledge vault and operating protocol for Claude Code. Task
completion is a computed fact rather than a claim, and the constraints a session
must respect are re-read from disk rather than remembered.

**Stage:** complete and in use. Built and verified in a single design-and-build
session. **Last updated:** 2026-08-08.

## Reference documentation

| Document | Covers |
|----------|--------|
| [[Context Ledger - Overview]] | The problem, what the system does, what it explicitly does not do, system diagram |
| [[Context Ledger - Requirements]] | Functional and non-functional requirements derived from what was built |
| [[Context Ledger - Session and Task Flows]] | Session lifecycle, task state machine, retrieval flow, where each is enforced |
| [[Context Ledger - System Architecture]] | Layers, components, key architectural properties and why |
| [[Context Ledger - Data Model]] | Frontmatter schema, task items, ledger entries, graph edges, state files |
| [[Context Ledger - CLI Specification]] | Every command, its refusals, and its exit codes |
| [[Context Ledger - Retrieval Pipeline]] | Chunking, incremental embedding, scoring, the manifest |
| [[Context Ledger - Setup and Installation]] | Fresh machine to working vault, both deployment modes |
| [[Context Ledger in Practice - Setup, Habits and Pitfalls]] | Setup checklist, the five habits that matter, dos and don'ts, reading a refusal |
| [[Context Ledger - Folder Structure]] | Layout, conventions, and where to add things |
| [[Context Ledger - Dependencies]] | Three packages, layer separation, known install problems |
| [[Context Ledger - Configuration Reference]] | Every config key, and what is deliberately not configurable |
| [[Context Ledger - Verification Strategy]] | How it was verified, what was found, what remains unverified |
| [[Context Ledger - Runbook]] | Operational procedures and how to read a refusal |
| [[Context Ledger - Known Issues and Limitations]] | Real guarantees, advisory ones, known holes, technical debt |

## Decision records

| ADR | Decision |
|-----|----------|
| [[ADR-001 Timestamps and identifier granularity]] | Second-granular ids validated against ISO `created`; timestamps never model-authored |
| [[ADR-002 Ledger as the source of truth]] | Append-only JSONL; note status is a projection |
| [[ADR-003 Guard only claimed and verified]] | Freeform before the first claim, CLI-only after |
| [[ADR-004 Verification levels L0 to L4]] | Levelled claims; L0–L2 need no oracle |
| [[ADR-005 Closed type vocabulary]] | Ten types, validator-enforced |
| [[ADR-006 Scope fields on frozen artifacts]] | `valid_for` and `not_valid_for` on every frozen note |
| [[ADR-007 Invariants are decisions with enforcement]] | No `invariant` type; `enforced_by` is a field |
| [[ADR-008 Frozen artifacts load unconditionally]] | Constraints bypass relevance scoring |
| [[ADR-009 Protocol lives in root CLAUDE.md]] | The only memory file re-injected after compaction |
| [[ADR-010 Logs excluded from retrieval]] | Reachable by graph, not by similarity |
| [[ADR-011 Flat vector store over a database]] | Brute-force cosine; fastembed over torch |
| [[ADR-012 Hooks as the enforcement layer]] | Block on tally, warn on check, advisory on write |
| [[ADR-013 Inputs and evidence are separate fields]] | An input can never satisfy a claim about an outcome |
| [[ADR-014 Standalone and linked deployment]] | Per-folder by default; `BRAIN_VAULT` for a shared vault |
| [[ADR-015 Retrieval weights are tuned from recorded misses]] | Ship the measuring tool, not the measurements |
| [[ADR-016 Provenance gates whether an artifact binds]] | `source` decides what binds; a quote is checked against user turns |
| [[ADR-017 Supersession is explicit and conflict is refused]] | Live is derived from edges, never recency; conflict is reported, not resolved |
| [[ADR-018 Anchors detect rot without invalidating]] | Drift means the ground moved, not that the claim is false |

## Conceptual reference

Two standalone teaching write-ups, independent of this implementation:

[[Context Retrieval for Agents - Index]] — why repeatable context matters more
than peak relevance, and how vector entry with graph expansion is built.

[[Verification-Gated Agent Work - Index]] — the incidents that motivated the
verification layer, their diagnoses, and the general principles.

## Open decisions and assumptions

> **Decision needed:** whether `updated` should be derived from git rather than
> written by Claude. It currently means "last touched by a tool", so notes edited
> directly in Obsidian are under-weighted by recency scoring.

> **Decision needed:** whether the Stop hook's two-block cap should be
> configurable, and whether exceeding it should escalate rather than silently
> proceeding.

> **Assumed:** retrieval weights are reasonable starting values. Unmeasured by
> design until real misses accumulate — record them with `brain.py eval add`, then
> `eval sweep`. See [[ADR-015 Retrieval weights are tuned from recorded misses]].

> **Assumed:** brute-force cosine holds to roughly 10,000 chunks. This is a
> calculation, not a measurement.

## Unverified

The `fastembed` encode path has never executed in this environment; the model
download is blocked by a proxy. All surrounding plumbing was verified with a stub
encoder. In this system's own terms: L2 on the pipeline, L0 on the backend.
Details in [[Context Ledger - Verification Strategy]].
