#!/usr/bin/env python3
"""PreToolUse(Write) — surface what already exists before a new note is created.

Advisory by design. Redundancy and parallel builds come from creating a second
version of something that already exists, and the cheapest fix is showing what
is already there at the moment of creation. Blocking would turn a knowledge base
into a permissions system, which is not what this vault is for.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from _common import read_event, vault_root, emit, clip  # noqa: E402

CONTENT_DIRS = {"00-Inbox", "10-Projects", "20-Areas", "30-Resources", "40-Archive"}

ev = read_event()
root = vault_root(ev.get("cwd"))
if root is None:
    emit({})

target = (ev.get("tool_input") or {}).get("file_path") or ""
if not target.endswith(".md"):
    emit({})

p = Path(target)
if p.exists():
    emit({})

try:
    rel = p.resolve().relative_to(root)
except (ValueError, OSError):
    emit({})

if not rel.parts or rel.parts[0] not in CONTENT_DIRS:
    emit({})

siblings = sorted(x for x in p.parent.glob("*.md") if x.name != p.name) if p.parent.exists() else []
if not siblings:
    emit({})

lines = [f"Creating a new note in {rel.parent.as_posix()}. {len(siblings)} note(s) already there:"]
for s in siblings[:30]:
    first = ""
    try:
        for ln in s.read_text(encoding="utf-8").splitlines():
            if ln.startswith("# "):
                first = " — " + ln[2:].strip()
                break
    except OSError:
        pass
    lines.append(f"  - {s.stem}{first}")
if len(siblings) > 30:
    lines.append(f"  ... and {len(siblings) - 30} more")
lines.append("If one of these already covers this, extend it instead of creating a parallel version.")

emit({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                             "additionalContext": clip("\n".join(lines))}})
