---
id: 20260808002442
type: documentation
project: context-ledger
created: 2026-08-08T00:24:42
updated: 2026-08-08T00:24:42
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Setup and Installation

From a fresh machine to a working vault. Written so someone who has never seen
the project can follow it without help.

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Python 3.9 or newer | 3.10 is what the system was verified on |
| pip | System python on macOS and Debian may require `--break-system-packages` |
| Network access | Only for the first `embed`, which downloads the encoder |
| Claude Code | For the hooks and slash commands; the CLI works without it |

## Install into a folder

The `context-ledger` skill does this interactively. Manually:

```bash
python scripts/install.py --target <DIR> --project <KEY> --name "<Name>" \
  [--mode standalone|linked] [--vault <PATH>] [--no-hooks] [--para]
```

| Flag | Effect |
|------|--------|
| `--target` | The folder to install into |
| `--project` | Short lowercase hyphenated key. Every note carries it; awkward to change later |
| `--mode standalone` | Folder carries its own tools, ledger and notes. Default |
| `--mode linked --vault P` | Folder points at a central vault via `BRAIN_VAULT` |
| `--para` | Create the PARA folders. Yes for a knowledge vault, usually no for a code repo |
| `--no-hooks` | Skip enforcement. Reasonable only while evaluating |
| `--force` | Overwrite existing files. Off by default |

The installer never overwrites without `--force`, merges into an existing
`.claude/settings.json` rather than replacing it, and scans the vault for existing
ids before issuing new ones.

## Dependencies

```bash
cd <DIR>
pip install -r requirements.txt
```

If that fails with an externally-managed-environment error:

```bash
pip install -r requirements.txt --break-system-packages
# or, preferred
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

## Verify the install

```bash
python tools/brain.py doctor
```

Expected output names the Python version, each package and the layer it serves,
the vault path, the active project, and which state files have been built.

```bash
python tools/brain.py check      # expect: check: clean
python tools/brain.py index
python tools/brain.py embed      # first run downloads ~50MB
```

> Copying files is not a working install. `doctor` reporting ready is.

## Layer independence

| Missing | Still works | Does not work |
|---------|-------------|---------------|
| `fastembed` or `numpy` | check, claim, transition, tally, prime, index, render, use | embed, query, bundle |
| `pyyaml` | nothing | everything |

If the model download is blocked by a proxy, the verification machinery is fully
functional. Report that as "retrieval unavailable" rather than "install failed" —
the distinction is real and materially different.

## Using it with Claude Code

Nothing goes in Claude's install directory. Claude Code reads configuration from
the folder it is launched in.

```bash
cd <DIR>
claude
```

`SessionStart` primes automatically and Claude should open by stating what it
loaded. `/prime` and `/brain` are available as slash commands.

If priming reports no active project, set it:

```bash
python tools/brain.py use <project-key>
```

## Linked mode

The installer writes `BRAIN_VAULT` into the repository's `.claude/settings.json`,
which Claude Code loads automatically. For shell use outside a session, set it
explicitly:

```bash
BRAIN_VAULT=/path/to/vault python /path/to/vault/tools/brain.py check
```
