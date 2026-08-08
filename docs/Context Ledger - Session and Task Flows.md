---
id: 20260808002423
type: documentation
project: context-ledger
created: 2026-08-08T00:24:23
updated: 2026-08-08T00:24:23
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Session and Task Flows

The three journeys that carry the system's value. Everything else is detail
around these.

## Session lifecycle

A session begins by loading state from disk rather than from conversation, and
ends by being gated on whether its claims hold.

```mermaid
sequenceDiagram
    participant U as User
    participant C as Claude Code
    participant H as Hooks
    participant B as brain.py
    participant D as Disk

    U->>C: start session in project folder
    C->>H: SessionStart (source: startup or compact)
    H->>B: prime
    B->>D: read hub, frozen artifacts, task note, ledger, handover
    D-->>B: contents
    B-->>H: priming document
    H-->>C: additionalContext
    C-->>U: states what was loaded

    U->>C: do the work
    C->>D: edits, runs, artifacts
    C->>B: claim <task> --evidence <path>
    B->>D: append transition, render task note

    C->>H: Stop
    H->>B: index, check, tally
    B-->>H: results
    alt tally failed
        H-->>C: block with reason
        C-->>U: reports failure verbatim
    else clean
        H-->>C: proceed
    end
```

The compaction case matters most. `SessionStart` fires again with source
`compact`, so the frozen artifacts are re-read rather than recalled from a
summary that has already discarded them.

## Task lifecycle

The state machine is deliberately asymmetric. Getting into `claimed` is guarded;
getting out of it is guarded; everything before it is plain markdown, because
nobody has an incentive to misreport that work has started.

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> in_progress: freeform, editable in markdown
    in_progress --> pending: freeform
    pending --> claimed: brain.py claim, requires evidence
    in_progress --> claimed: brain.py claim, requires evidence
    claimed --> verified: tally only, artifacts must support target
    claimed --> blocked: requires reason
    claimed --> dropped: requires reason
    verified --> blocked: requires reason
    pending --> blocked: requires reason
    pending --> dropped: requires reason
    blocked --> in_progress: freeform
    verified --> [*]
    dropped --> [*]
```

> Before a task is first claimed, its status is prose you may edit. Once claimed,
> it is CLI-only. The boundary sits exactly where the incentive to misreport
> begins.

The `verified` transition has no CLI path at all. `brain.py transition <task>
verified` refuses by name, and the only writer is the tally process, which reaches
that state by recomputation rather than instruction.

## Retrieval flow

```mermaid
flowchart LR
    Q["question"] --> E["embed query"]
    E --> V["cosine over chunk vectors"]
    V --> S["top-k seed chunks"]
    S --> M["map chunks to note ids"]
    M --> G["graph expansion, 1-2 hops"]
    G --> SC["weighted score:<br/>cosine, hop, recency,<br/>project, hub bonus"]
    SC --> R["ranked candidates"]

    P["project hub"] --> U["unconditional set"]
    F["frozen artifacts"] --> U
    T["task note"] --> U

    U --> BD["bundle"]
    R --> BD
    BD --> MF["manifest:<br/>included, why, score,<br/>below the cut, backend"]
```

The unconditional set bypasses scoring entirely. This is the structural answer to
architectural drift: a decision that governs the project cannot fail to load
because a query happened to phrase things differently.

## Where each flow is enforced

| Flow | Enforced by | Advisory only |
|------|-------------|---------------|
| Session start | SessionStart hook runs priming | Whether Claude acts on what it loaded |
| Task claim | CLI refuses without usable evidence | — |
| Task verification | tally recomputes from artifacts | L3/L4 assertion meaningfulness |
| Session end | Stop hook blocks on tally failure | check results are advisory |
| Note creation | — | PreToolUse lists existing notes |
| Retrieval | Unconditional set always included | Whether the bundle is read |
