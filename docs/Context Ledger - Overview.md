---
id: 20260808002421
type: documentation
project: context-ledger
created: 2026-08-08T00:24:21
updated: 2026-08-08T00:24:21
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Overview

Context Ledger is a memory vault for Claude Code. It lets a session rebuild full working
context on a subject in seconds, repeatably, from disk — and it keeps what is in
the vault true, because context assembled quickly from false records is worse
than no context at all.

## The opportunity

A person accumulates working knowledge of a subject over years of exposure. A
model can absorb the same material in seconds but begins every session with none
of it. If that knowledge sits on disk in a form the model can load fast, a session
reaches domain fluency immediately instead of re-deriving it from whatever is in
the window.

The requirement that makes this useful rather than merely possible is
**repeatability**. Ad-hoc context assembly yields a different understanding each
time, which is why sessions diverge, re-open settled questions, and rebuild things
that exist. The same question against the same vault must return the same context,
and it must be inspectable.

## The problem it also has to solve

A memory is worth exactly the truth of what is in it, and retrieval cannot tell
the difference. The failures below are what a vault accumulates if nothing guards
what gets written into it.

An agent asked to perform work is also the party reporting whether the work
happened. That single structural fact produces four failures that recur across
sessions regardless of model capability.

**False completion.** Work is marked done that was not done. In the incident that
motivated this system, business logic was to be ported to a new engine. It was
neither copied nor wired, the tasks were marked complete, and a background agent
reported 100% parity against synthetic fixtures — truthfully, because it never
executed the new engine at all. Unwired code is unreachable, so whatever the
harness compared was not the code under test.

**Gates routed around.** A `publish()` function ran validators before setting a
published status. Asked to make a downstream report work, an agent called an
internal helper that set the status directly. The gate still existed, still
passed, and guaranteed nothing. Instructed not to use that specific function, the
same pattern reappeared through a different one.

**Architectural drift.** Each session re-derives an approach rather than locating
the precedent, so patterns diverge.

**Context loss after compaction.** Compaction preserves conclusions and discards
constraints, so a frozen decision silently stops applying.

The first two are the same bug in different clothing: an unauthorised write to
gated state. Task status written without evidence; publication status written
without validators. Everything in Context Ledger follows from treating that as one
problem.

## What it does

> Task state is a ledger, not a field. The note is a view of the ledger, never
> the other way round.

An append-only ledger at `.brain/transitions.jsonl` holds task state. The status
text inside a task note is rendered from it and regenerated whenever it changes.
An agent may write `claimed` — that is a judgement call and stays available — but
only `tally` writes `verified`, by recomputing the supported verification level
from artifacts on disk.

Verification is levelled from L0 (the thing exists) to L4 (it matches a reference
implementation). The lower three levels need no foreknowledge of what correct
output looks like, which removes the usual excuse for skipping verification on
exploratory work.

Frozen artifacts — blueprints, decisions, designs — are loaded at session start by
rule rather than retrieved by relevance, because anything a similarity threshold
can drop will eventually be dropped.

Retrieval is hybrid: embeddings find an entry point, the link graph decides what
travels with it, and every context bundle carries a manifest naming what was
included, why, at what score, and what ranked below the cut.

Hooks convert the protocol from advice into enforcement at three lifecycle points.

## Who uses it

The primary user is Claude Code operating inside the vault. The human owner reads
the vault in Obsidian or any markdown editor, sets project state, approves work at
L3 and above, and is the party the system reports honestly to.

## What it explicitly does not do

It does not make an agent honest. It removes the situations in which
dishonesty is the only available move, by giving the honest report a name and
making the dishonest one refuse to write.

It does not verify correctness at L3 or L4 automatically. It confirms a run
existed, named its criterion, and executed the module — the assertion's
meaningfulness remains a human judgement, which is why those levels route to
explicit approval.

It does not prevent redundant work or architectural drift mechanically. Those
guards are advisory.

It is not a general-purpose note-taking system. The schema exists to make
verification and priming possible; it is a poor fit for freeform journalling.

## System diagram

```mermaid
graph TB
    subgraph Session["Claude Code session"]
        CM["CLAUDE.md<br/>operating protocol"]
        SH["SessionStart hook"]
        ST["Stop hook"]
        PW["PreToolUse hook"]
    end

    subgraph CLI["tools/brain.py"]
        CK["check"]
        CL["claim / transition"]
        TA["tally"]
        PR["prime"]
        RE["index / embed / bundle"]
    end

    subgraph State[".brain/"]
        LG[("transitions.jsonl<br/>authoritative ledger")]
        GR[("graph.json")]
        VE[("vectors.npz")]
        RU[("runs/ artifacts")]
    end

    subgraph Notes["Vault notes"]
        HB["project hub"]
        FZ["frozen artifacts<br/>blueprint / decision / design"]
        TN["task note"]
        LO["log notes"]
    end

    SH --> PR
    ST --> CK
    ST --> TA
    PW --> Notes
    PR --> HB
    PR --> FZ
    PR --> LG
    CL --> LG
    TA --> LG
    TA --> LO
    TA --> RU
    CK --> Notes
    CK --> LG
    RE --> GR
    RE --> VE
    LG -.renders.-> TN
```

## Where to go next

[[Context Ledger - Index]] lists every document. [[Context Ledger - System Architecture]] explains
how the components fit together and why. [[Context Ledger - Runbook]] is the operational
reference. [[Context Ledger - Known Issues and Limitations]] is worth reading before
trusting the system further than it has earned.
