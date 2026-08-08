#!/usr/bin/env python3
"""Stop — refresh the index, then gate the turn on vault truth.

check is advisory: schema and link problems are surfaced but do not block.
tally is blocking: a claim that exceeds what the artifacts support stops the
turn, because that is the failure this vault exists to prevent.

Blocking is capped per session. A gate that can trap a session is a gate that
gets removed, and then it protects nothing.
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from _common import read_event, vault_root, run, emit, clip  # noqa: E402

MAX_BLOCKS = 2

ev = read_event()
root = vault_root(ev.get("cwd"))
if root is None:
    emit({})

# Keep the memory current. The index is cheap; embedding is incremental and
# touches only what changed, so a normal turn re-encodes a handful of chunks.
# Left to a manual command this silently goes stale, and stale retrieval
# degrades exactly what the vault is for — fast, repeatable context.
run(root, "index", timeout=60)
embed_code, embed_out = run(root, "embed", timeout=120)

parts: list[str] = []
if embed_code != 0:
    # Report the actionable line, not the traceback. A wall of stack frames
    # crowds out the tally result, which is the part that matters.
    tail = [ln for ln in embed_out.strip().splitlines() if ln.strip()]
    summary = tail[-1][:300] if tail else "no output"
    parts.append("`brain.py embed` did not complete, so semantic retrieval is stale "
                 "until it is re-run. Retrieval degrades; verification is unaffected.\n"
                 f"  {summary}")

check_code, check_out = run(root, "check")
if check_code != 0:
    parts.append("`brain.py check` reported blocking errors (advisory here — "
                 "not stopping the turn, but the vault is not clean):\n\n" + check_out.strip())

tally_code, tally_out = run(root, "tally")
blocked = False
if tally_code != 0 and "no project" not in tally_out and "no task note" not in tally_out:
    blocked = True
    parts.append("`brain.py tally` failed:\n\n" + tally_out.strip())

if not parts:
    emit({})

if blocked:
    state = root / ".brain" / "stop-blocks.json"
    sid = str(ev.get("session_id", "unknown"))
    try:
        counts = json.loads(state.read_text()) if state.exists() else {}
    except (json.JSONDecodeError, OSError):
        counts = {}
    n = int(counts.get(sid, 0)) + 1
    counts[sid] = n
    try:
        state.write_text(json.dumps(counts))
    except OSError:
        pass

    if n <= MAX_BLOCKS:
        emit({"decision": "block", "reason": clip(
            "\n\n".join(parts)
            + "\n\nDo not weaken a check to make this pass. Either produce the "
              "missing evidence, or transition the task to blocked with a reason. "
              "Report this output verbatim to the user — do not summarize the failure away."
        )})

emit({"hookSpecificOutput": {"hookEventName": "Stop",
                             "additionalContext": clip("\n\n".join(parts))}})
