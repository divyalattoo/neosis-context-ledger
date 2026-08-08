---
id: 20260808002419
type: project
project: noesis
created: 2026-08-08T00:24:19
updated: 2026-08-08T00:24:19
aliases: []
tags: []
up: null
key: noesis
state: active
---

# Noesis

A verification-gated knowledge vault and operating protocol for Claude Code. Task
completion is a computed fact rather than a claim, and the constraints a session
must respect are re-read from disk rather than remembered.

## What this is

Noesis is two things that reinforce each other. The first is an operating
protocol — `CLAUDE.md` — that fixes how a session starts, how work proceeds, and
what may be claimed. The second is a small toolchain that makes the parts of that
protocol which can be checked mechanically actually refuse when they are violated.

The project is complete and in use. Its own documentation lives inside it, which
is the intended demonstration: if the system cannot document itself under its own
rules, the rules are wrong.

## Task note

[[tasks-noesis]]

## Documentation

[[Noesis - Index]] — reference documentation and decision records.
[[Noesis in Practice - Setup, Habits and Pitfalls]] — setup, habits, dos and don'ts.

Conceptual write-ups, independent of this implementation:
[[Context Retrieval for Agents - Index]] and
[[Verification-Gated Agent Work - Index]].

## Frozen artifacts

Loaded unconditionally at every session start.

### Decisions

Architecture decision records live in `10-Projects/noesis/decisions/` and are
listed in [[Noesis - Index]].

### Blueprints

None. The system was designed conversationally and verified by execution; the
decision records carry the design rationale.

### Designs

None as separate notes.

## Index notes

[[Noesis - Index]]

## Open questions

Whether the Stop hook's two-block cap should be configurable, and whether
`updated` should be derived from git rather than written by Claude.
