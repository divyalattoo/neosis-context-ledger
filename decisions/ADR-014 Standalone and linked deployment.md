---
id: 20260808002441
type: decision
project: context-ledger
created: 2026-08-08T00:24:41
updated: 2026-08-08T00:24:41
aliases: []
tags: []
up: "[[hub-context-ledger]]"
valid_for: ["installing into code repositories"]
not_valid_for: ["shared multi-user vaults"]
supersedes: null
retires: null
reinstates: null
topic: deployment-topology
source: user
quote: "also do i need to set it up for every project folder? if yes thats good as well"
session: cowork-20260808-design
enforced_by: tools/brain_core.py::vault_root
severity: advisory
---

# ADR-014 — Standalone and linked deployment

## Decision

Standalone is the default: each folder carries its own `.brain` ledger, tools,
protocol and notes. Linked mode points a folder at a central vault through
`BRAIN_VAULT`, written into `.claude/settings.json` by the installer. The
environment variable takes precedence over directory walking.

## Context

The vault holds knowledge; code lives in repositories elsewhere. Two models were
possible: notes centralised with paths resolving across repositories, or the
system installed per folder.

Centralisation fragments in a subtler way than it appears — hooks are configured
per project directory, so a central vault only enforces anything in sessions
launched inside it. Per-folder installation means the hooks always fire and no
path resolution crosses a repository boundary.

## Chosen

Both, with standalone as the default and linked available where knowledge
genuinely spans repositories.

## Consequences

In standalone mode, memory does not cross project boundaries. This is usually
correct — a decision about one codebase rarely binds another, which is `ADR-006`
applied at the filesystem level — but it is a real limitation when a genuine
cross-cutting rule exists.

The environment variable wins over directory walking because a repository that has
opted into a shared vault should not silently fall back to a local one it happens
to contain. Silent fallback would mean writing to the wrong ledger.

`BRAIN_VAULT` goes in `settings.json` rather than a dotenv file, because Claude
Code loads settings automatically and a file nothing sources would leave the hooks
pointing at the wrong vault while appearing configured.
