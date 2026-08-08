---
id: 20260808002425
type: documentation
project: context-ledger
created: 2026-08-08T00:24:25
updated: 2026-08-08T00:24:25
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Data Model

The vault is markdown files with YAML frontmatter; the machine state is three
files under `.brain/`. There is no database. The schema below is what `check`
enforces.

## Entities

```mermaid
erDiagram
    PROJECT ||--o{ NOTE : "contains"
    PROJECT ||--|| TASKNOTE : "has exactly one"
    TASKNOTE ||--o{ TASKITEM : "holds"
    TASKITEM ||--o{ TRANSITION : "accumulates"
    TASKITEM ||--o{ EVIDENCE : "cites"
    LOG ||--o{ EVIDENCE : "produces"
    TASKITEM }o--|| BLUEPRINT : "criterion"
    TASKITEM }o--o{ FROZEN : "attachments"
    NOTE }o--|| NOTE : "up"

    PROJECT {
        string id PK
        string key UK
        string state
    }
    NOTE {
        string id PK
        string type
        string project FK
        datetime created
        datetime updated
        string up FK
    }
    TASKITEM {
        string tid PK
        string description
        string target
        string touches
        string criterion FK
        string reference
    }
    TRANSITION {
        datetime ts
        string from
        string to
        string reason
        string actor
    }
    LOG {
        string id PK
        string task FK
        string outcome
        string artifact
        string covered
        string asserts
    }
```

## Note frontmatter

Required on every note. `check` blocks on a missing field.

| Field | Type | Notes |
|-------|------|-------|
| `id` | 14-digit string | Immutable. From the system clock. Must agree with `created`. |
| `type` | enum | One of ten. Inventing a type is a blocking error. |
| `project` | string or null | Single value. Must match an existing project hub's `key`. |
| `created` | ISO 8601 | Immutable. `YYYY-MM-DDTHH:MM:SS`. |
| `updated` | ISO 8601 | Rewritten on every edit. |
| `aliases` | list | Obsidian link resolution. |
| `tags` | list | Free vocabulary. Also produces soft graph edges when shared by 12 notes or fewer. |
| `up` | wikilink or null | Exactly one parent. Null only on project hubs. |

> The `id` and `created` fields encode the same fact at different resolutions, and
> `check` asserts they agree. That redundancy is the cheapest available guard
> against a hand-edited or fabricated timestamp.

## Type-specific fields

| Type | Additional fields |
|------|-------------------|
| `project` | `key` (must match child notes' `project`), `state` — human-set only |
| `blueprint` | `acceptance` (required, blocking), `valid_for`, `not_valid_for`, `supersedes` |
| `decision` | `topic`, `source`, `quote`, `session`, `cite`, `valid_for`, `not_valid_for`, `supersedes`, `retires`, `reinstates`, `anchor`, `enforced_by`, `severity` |
| `documentation` | `source` |
| `log` | `run`, `task`, `process`, `started`, `ended`, `outcome`, `artifact`, `covered`, `asserts` |

`enforced_by` turns a decision into a mechanical check. When set, `severity` is
required, and the referenced checker must resolve or `check` fails closed.

`acceptance` is what separates a blueprint from a design. If the statement of what
would prove the thing correct cannot be written, the note is not a blueprint yet.

## Provenance and lifecycle

| Field | Meaning |
|---|---|
| `topic` | The axis a decision governs. Two live decisions sharing one is blocking. |
| `source` | `user`, `document` or `derived`. Only the first two bind. |
| `quote` | Verbatim user words. Checked against user turns in the session transcript. |
| `session` | Session id, resolved through `.brain/sessions.json` to a transcript path. |
| `cite` | Note id or path, required for `source: document`. |
| `supersedes` | Ids this replaces. Live status is derived from these edges, never stored. |
| `retires` | Ids that no longer apply, with no replacement. |
| `reinstates` | Id whose rule this restores. The reinstating note restates the rule in full. |
| `anchor` | Code this rests on: `path`, optional `symbol` or `lines`, and `sha`. |

> A `derived` note may not supersede or retire a `user`- or `document`-sourced
> one. Without that rule the provenance layer is decorative: an inference could
> retire an instruction and the vault would enforce the guess.

## Task items

Task items live in the body of the project's single task note, not in
frontmatter, because there are many per note and they accumulate.

```markdown
- [ ] 20260801110000-01 :: Discount logic present in new engine and invoked from pipeline entry
      status: pending
      target: L4
      criterion: 20260801113000#acceptance
      touches: src/engine/discount.py
      reference: src/legacy/engine.py
      attachments: [20260801113000, 20260801090000]
      evidence: []
      parent:
      depends_on: []
```

| Field | Meaning |
|-------|---------|
| task id | Source document id, then a monotonic suffix. Immutable, never reused. |
| `description` | An observable outcome, not an activity. "Logic present and invoked" is checkable; "port the logic" is not. |
| `status` | Rendered from the ledger once claimed. Freeform before that. |
| `target` | Declared at plan time. A task without one is underspecified and blocks. |
| `criterion` | Required at L3 and above. Points at a blueprint's acceptance. |
| `touches` | The artifact this task changes. Cross-referenced against a log's `covered`. |
| `reference` | Required at L4. The implementation being matched. |
| `attachments` | Inputs — blueprints, decisions, designs. Never evidence. |
| `evidence` | Outputs — run artifacts. Must exist and be non-empty. |
| `parent` | A parent cannot be verified while any child is not. |

> `attachments` and `evidence` are separated because merging them is how "the
> blueprint says so" starts reading as proof that the code conforms.

## Ledger entries

One JSON object per line in `.brain/transitions.jsonl`. Append-only.

```json
{"kind": "transition", "ts": "2026-08-07T23:52:55", "task": "20260801110000-01",
 "from": "pending", "to": "claimed",
 "evidence": [".brain/runs/parity-88.json"], "actor": "agent"}
{"kind": "approval", "ts": "2026-08-07T23:53:03", "task": "20260801110000-01",
 "note": "checked premium-tier branch by hand", "actor": "user"}
{"kind": "transition", "ts": "2026-08-07T23:53:03", "task": "20260801110000-01",
 "from": "claimed", "to": "verified", "supported": "L4", "actor": "tally"}
{"kind": "transition", "ts": "2026-08-07T23:53:03", "task": "20260801110000-01",
 "from": "verified", "to": "blocked", "reason": "downstream contract changed",
 "actor": "agent"}
```

Read as a sequence, that last line is self-indicting in a way a status field never
could be: a retreat out of `verified`, against a claim whose recorded evidence
should have made it impossible. Diagnosing the original incident required
searching a transcript; here it is four lines.

## Machine state files

| File | Contents | Versioned |
|------|----------|-----------|
| `.brain/transitions.jsonl` | The ledger | Yes, deliberately |
| `.brain/config.yaml` | Types, statuses, retrieval weights | Yes |
| `.brain/active` | Active project key | Yes |
| `.brain/graph.json` | Resolved nodes and typed edges | Regenerable |
| `.brain/vectors.npz` | Float32 chunk embeddings | No, gitignored |
| `.brain/chunks.json` | Chunk metadata parallel to the vector rows | No |
| `.brain/hashes.json` | Content hash per note, plus `__backend__` | No |
| `.brain/ids.json` | Id-to-path snapshot for move detection | No |
| `.brain/runs/` | Run artifacts | No |

## Graph edges

| Kind | Source |
|------|--------|
| `up` | frontmatter parent |
| `wikilink` | body links |
| `attachment` | task item attachments |
| `criterion` | task item criterion |
| `task` | log's task field |
| `asserts` | log's asserts field |
| `supersedes` | frontmatter |
| `tag` | shared tag, only when 12 notes or fewer carry it |

The tag cap exists because a tag applied to everything carries no signal and would
make the graph dense enough that hop distance stops discriminating.
