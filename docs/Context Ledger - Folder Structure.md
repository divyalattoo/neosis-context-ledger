---
id: 20260808002443
type: documentation
project: context-ledger
created: 2026-08-08T00:24:43
updated: 2026-08-08T00:24:43
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Folder Structure

```
vault/
├── CLAUDE.md              operating protocol; re-injected after compaction
├── README.md              orientation; excluded from vault scanning
├── requirements.txt
├── .claude/
│   ├── settings.json      hook registration; BRAIN_VAULT in linked mode
│   ├── commands/          /prime and /brain slash commands
│   ├── hooks/             session_start.py, stop.py, pre_write.py, _common.py
│   └── rules/             path-scoped conventions; NOT compaction-safe
├── .brain/
│   ├── config.yaml        types, statuses, retrieval weights
│   ├── transitions.jsonl  the ledger — versioned, never ignored
│   ├── active             active project key
│   ├── graph.json         resolved link graph; regenerable
│   ├── vectors.npz        chunk embeddings; gitignored
│   ├── chunks.json        chunk metadata parallel to vector rows
│   ├── hashes.json        content hashes and embedding backend
│   ├── ids.json           id-to-path snapshot for move detection
│   └── runs/              run artifacts referenced by evidence
├── tools/
│   ├── brain_core.py      shared model: notes, task items, ledger, config
│   ├── brain.py           CLI
│   ├── indexer.py         link resolution and graph
│   ├── embedder.py        chunking and vectors
│   └── retriever.py       scoring and bundles
├── templates/             frontmatter per note type
├── 00-Inbox/              default when project or type is uncertain
├── 10-Projects/<key>/     hub, task note, and that project's notes
├── 20-Areas/              ongoing responsibilities
├── 30-Resources/          reference material
└── 40-Archive/            closed work
```

## Conventions and why they exist

**`tools/`, `templates/`, `.brain/` and `.claude/` are excluded from note
scanning.** They contain markdown that is not a note, and validating it against
the note schema would produce noise that trains you to ignore `check`.

**`CLAUDE.md` and `README.md` are excluded by name.** The first is protocol, the
second is orientation; neither is a vault note.

**Each project owns a folder under `10-Projects/`** containing its hub, its single
task note, and its notes. Documentation and decision subfolders are conventional
rather than enforced — `check` cares about frontmatter and link structure, not
paths.

**One task note per project**, enforced. A second one is a blocking error, because
splitting the list is how items go missing.

**New notes go to `00-Inbox`** unless both project and type are certain. The
inbox is a review queue rather than a filing failure.

**Filenames stay human-readable.** Ids live in frontmatter, so a note can be
renamed or moved without breaking the graph — links resolve through ids and
`check` reports a moved id rather than a broken reference.

**Raw run output goes to `.brain/runs/`, never into the vault.** A log note is a
frontmatter wrapper pointing at the artifact. Without that split the vault fills
with machine output and retrieval drowns.

## Where to add things

| Adding | Goes |
|--------|------|
| A new project | `10-Projects/<key>/` with a hub and a task note |
| A decision or blueprint | The project's folder; it becomes a frozen artifact automatically by type |
| Reference material | `30-Resources/`, with `source` in frontmatter |
| A new CLI command | A `cmd_*` function in `brain.py` plus a subparser |
| Shared parsing logic | `brain_core.py`, never a second parser |
| A new hook | `.claude/hooks/`, registered in `settings.json`, never raising |
