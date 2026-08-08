#!/usr/bin/env python3
"""SessionStart — prime the session from disk.

Fires on startup, resume, clear, compact and fork. The compact case is the one
that matters: after compaction the conversation retains conclusions and drops
constraints, so frozen artifacts are re-read from disk rather than recalled.

Context only. This hook cannot block, and does not try to.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))
from _common import read_event, vault_root, run, emit, clip  # noqa: E402

ev = read_event()
root = vault_root(ev.get("cwd"))
if root is None:
    emit({})

# Record where this session's transcript lives. Without it a quote on a
# decision cannot be checked back to the user's own words, and provenance
# degrades to self-attestation.
try:
    import datetime
    sys.path.insert(0, str(root / "tools"))
    from provenance import record_session
    record_session(root, str(ev.get("session_id") or ""),
                   str(ev.get("transcript_path") or ""),
                   datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))
except Exception:
    pass  # never let bookkeeping take the session down

source = ev.get("source", "startup")
code, out = run(root, "prime")

if code != 0:
    body = (
        "VAULT PRIMING FAILED — no active project could be identified.\n\n"
        + out.strip()
        + "\n\nAsk which project this session is about. Do not infer it from "
          "conversation, and do not begin execution from conversation context alone."
    )
else:
    header = (
        "Context was just compacted. The following was re-read from disk because "
        "compaction preserves conclusions and discards constraints.\n\n"
        if source == "compact" else
        "Vault priming (read from disk at session start):\n\n"
    )
    body = header + out.strip() + (
        "\n\nState what you loaded before beginning, and say which artifacts are "
        "binding. Only the BINDING section applies. Working assumptions are "
        "inferences, not settled rules — do not cite one as a basis, and do not "
        "promote one to a decision without the user's own words behind it. "
        "Check each binding artifact's not_valid_for before using it as an oracle."
    )

emit({"hookSpecificOutput": {"hookEventName": "SessionStart",
                             "additionalContext": clip(body)}})
