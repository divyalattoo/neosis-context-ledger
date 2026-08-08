"""
provenance.py — where a frozen artifact came from, whether it still applies,
and whether the ground under it has moved.

Three independent problems, deliberately kept separate because they fail
differently and a note can be in trouble on one axis while fine on the others.

ORIGIN — did this come from the user, from a document, or from the agent's own
inference? The dangerous case is an inference recorded as a decision: frozen
artifacts read as settled, so a wrong one binds harder than a wrong sentence in
conversation ever could. `derived` notes therefore never bind. Promotion to
`user` requires a verbatim quote that is checked against the user's own turns in
the session transcript — searching the whole transcript would let an agent quote
its own earlier sentence back as if the user had said it, which is the same
failure wearing better clothes.

LIFECYCLE — is this still in force? Live status is derived from explicit edges,
never stored and never inferred from recency. Two decisions can share a topic and
be orthogonal, so "latest wins" would silently kill a live rule. A decision is
live unless something explicitly supersedes or retires it, and two live decisions
on one topic with no edge between them is refused rather than resolved: detection
is mechanical, resolution is judgement.

ANCHORING — has the code this rests on changed? A drifted anchor does not
invalidate the claim; it establishes that the ground moved. The note still loads,
banner-first.
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path
from typing import Any

from brain_core import Note, Vault

SOURCES = ("user", "document", "derived")
FROZEN_TYPES = ("blueprint", "decision", "design")


# ---------------------------------------------------------------- session registry

def sessions_path(root: Path) -> Path:
    return root / ".brain" / "sessions.json"


def load_sessions(root: Path) -> dict[str, dict]:
    p = sessions_path(root)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def record_session(root: Path, session_id: str, transcript: str, ts: str) -> None:
    """Called by the SessionStart hook. Without this the vault has no way to
    resolve a quote back to the conversation it came from."""
    if not session_id or not transcript:
        return
    reg = load_sessions(root)
    entry = reg.get(session_id, {})
    entry["transcript"] = transcript
    entry.setdefault("first_seen", ts)
    entry["last_seen"] = ts
    reg[session_id] = entry
    p = sessions_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(reg, indent=2), encoding="utf-8")


# ---------------------------------------------------------------- quote checking

def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _user_text(entry: dict) -> str:
    """Pull user-authored text out of one transcript line.

    Only user turns count. A quote matched against the whole transcript proves
    nothing about who said it.
    """
    if entry.get("type") not in (None, "user") and entry.get("role") != "user":
        return ""
    msg = entry.get("message") or entry
    if isinstance(msg, dict):
        if msg.get("role") not in (None, "user"):
            return ""
        content = msg.get("content")
    else:
        content = msg
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            b.get("text", "") for b in content
            if isinstance(b, dict) and b.get("type") == "text"
        )
    return ""


def verify_quote(root: Path, quote: str, session_id: str | None) -> tuple[str, str]:
    """Returns (status, detail).

    found        — the string appears verbatim in a user turn
    not_found    — the transcript is readable and the string is absent: fabricated
    unverifiable — no session recorded, or the transcript is unreachable

    `unverifiable` is not a failure. A vault cloned to another machine has no
    local transcripts, and absence of evidence is not evidence of fabrication.
    """
    if not session_id:
        return "unverifiable", "no session recorded on the note"
    reg = load_sessions(root)
    entry = reg.get(str(session_id))
    if not entry:
        return "unverifiable", f"session '{session_id}' is not in the registry"
    tpath = Path(entry.get("transcript", ""))
    if not tpath.exists():
        return "unverifiable", f"transcript not reachable at {tpath}"

    needle = _normalise(quote)
    if not needle:
        return "not_found", "quote is empty"

    try:
        for line in tpath.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if needle in _normalise(_user_text(obj)):
                return "found", "matched a user turn"
    except OSError as exc:
        return "unverifiable", f"could not read transcript: {exc}"
    return "not_found", "not present in any user turn of that session"


# ---------------------------------------------------------------- lifecycle

def _ids(val: Any) -> list[str]:
    if val in (None, "", "null"):
        return []
    if isinstance(val, list):
        return [str(x).strip().strip("[]") for x in val if str(x).strip()]
    s = str(val).strip().strip("[]")
    return [x.strip().strip("\"'") for x in s.split(",") if x.strip()]


def lifecycle(v: Vault, project: str | None = None) -> dict[str, Any]:
    """Compute which frozen artifacts are live, and why the others are not.

    Derived on every read rather than stored. A stored status is a second copy
    of a fact, and the second copy is the one that goes stale.
    """
    notes = [n for n in v.notes
             if n.type in FROZEN_TYPES and (project is None or n.project == project)]
    by_id = {n.id: n for n in notes if n.id}

    replaced: dict[str, list[tuple[str, str]]] = {}
    edges: list[tuple[str, str, str]] = []
    dangling: list[tuple[str, str, str]] = []

    for n in notes:
        if not n.id:
            continue
        for kind in ("supersedes", "retires"):
            for target in _ids(n.fm.get(kind)):
                edges.append((n.id, target, kind))
                if target not in by_id:
                    dangling.append((n.id, target, kind))
                    continue
                replaced.setdefault(target, []).append((n.id, kind))

    # Cycles first, on the replacer -> target graph. They have to be found
    # explicitly rather than falling out of the live computation: a note that is
    # simply superseded is not on a cycle, and reporting it as one is a false
    # accusation of the kind that teaches people to ignore the checker.
    adj: dict[str, list[str]] = {nid: [] for nid in by_id}
    for src, target, _kind in edges:
        if target in by_id and src in adj:
            adj[src].append(target)

    WHITE, GREY, BLACK = 0, 1, 2
    colour = {nid: WHITE for nid in by_id}
    cycles: set[str] = set()

    def visit(u: str, stack: list[str]) -> None:
        colour[u] = GREY
        stack.append(u)
        for w in adj[u]:
            if colour[w] == GREY:
                cycles.update(stack[stack.index(w):])
            elif colour[w] == WHITE:
                visit(w, stack)
        stack.pop()
        colour[u] = BLACK

    for nid in by_id:
        if colour[nid] == WHITE:
            visit(nid, [])

    # A note is live unless something live replaces it. Recursive by definition:
    # a superseded superseder cannot keep the note it replaced buried.
    memo: dict[str, bool] = {}

    def is_live(nid: str) -> bool:
        if nid in cycles:
            return False
        if nid in memo:
            return memo[nid]
        memo[nid] = True
        result = True
        for r, _kind in replaced.get(nid, []):
            if r in by_id and r not in cycles and is_live(r):
                result = False
                break
        memo[nid] = result
        return result

    live = {nid for nid in by_id if is_live(nid)}
    cycles = sorted(cycles)

    return {
        "notes": by_id,
        "live": live,
        "replaced": replaced,
        "edges": edges,
        "dangling": dangling,
        "cycles": cycles,
    }


def conflicts(v: Vault, lc: dict) -> list[dict]:
    """Two live decisions sharing a topic with no edge between them.

    Refused, never resolved. Picking one would be the system exercising
    judgement it has no basis for.
    """
    by_topic: dict[str, list[str]] = {}
    for nid in lc["live"]:
        n = lc["notes"][nid]
        topic = n.fm.get("topic")
        if topic:
            by_topic.setdefault(str(topic), []).append(nid)

    out = []
    for topic, ids in by_topic.items():
        if len(ids) > 1:
            out.append({"topic": topic, "ids": sorted(ids),
                        "titles": [lc["notes"][i].stem for i in sorted(ids)]})
    return out


# ---------------------------------------------------------------- anchors

def _norm_source(text: str) -> str:
    """Line endings and trailing whitespace only.

    Deliberately not a formatter-insensitive hash. A reformat will register as
    drift, and that is an acceptable false positive: reformatting a module is a
    reasonable moment to re-read the decisions resting on it. Engineering the
    signal away would also suppress real changes.
    """
    return "\n".join(ln.rstrip() for ln in text.replace("\r\n", "\n").split("\n")).strip()


def _symbol_source(text: str, symbol: str) -> str | None:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name == symbol:
                seg = ast.get_source_segment(text, node)
                if seg:
                    return seg
    return None


def anchor_hash(root: Path, spec: dict) -> tuple[str | None, str]:
    """Returns (hash, detail). hash is None when the target cannot be found."""
    rel = spec.get("path")
    if not rel:
        return None, "anchor has no path"
    p = root / str(rel)
    if not p.exists():
        return None, f"file missing: {rel}"
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return None, f"unreadable: {exc}"

    symbol = spec.get("symbol")
    lines = spec.get("lines")

    if symbol:
        seg = _symbol_source(text, str(symbol))
        if seg is None:
            return None, f"symbol '{symbol}' not found in {rel}"
        target, what = seg, f"{rel}::{symbol}"
    elif lines:
        m = re.match(r"^(\d+)\s*-\s*(\d+)$", str(lines))
        if not m:
            return None, f"bad line range '{lines}'"
        a, b = int(m.group(1)), int(m.group(2))
        rows = text.split("\n")[a - 1:b]
        if not rows:
            return None, f"line range {lines} is outside {rel}"
        target, what = "\n".join(rows), f"{rel}:{lines}"
    else:
        target, what = text, str(rel)

    h = hashlib.sha256(_norm_source(target).encode("utf-8")).hexdigest()[:16]
    return h, what


def check_anchors(root: Path, note: Note) -> list[dict]:
    """Per-anchor status: ok, drifted, or missing."""
    specs = note.fm.get("anchor") or []
    if isinstance(specs, dict):
        specs = [specs]
    out = []
    for spec in specs:
        if not isinstance(spec, dict):
            out.append({"status": "missing", "detail": f"malformed anchor: {spec!r}"})
            continue
        got, what = anchor_hash(root, spec)
        recorded = spec.get("sha")
        if got is None:
            out.append({"status": "missing", "detail": what, "target": spec.get("path")})
        elif not recorded:
            out.append({"status": "drifted", "detail": f"{what} has no recorded sha",
                        "target": spec.get("path"), "computed": got})
        elif str(recorded) != got:
            out.append({"status": "drifted", "detail": what,
                        "target": spec.get("path"),
                        "recorded": str(recorded), "computed": got})
        else:
            out.append({"status": "ok", "detail": what, "target": spec.get("path")})
    return out


def note_status(root: Path, v: Vault, note: Note, lc: dict) -> dict:
    """Everything a reader needs to know before relying on a frozen artifact."""
    nid = note.id or ""
    source = str(note.fm.get("source") or "").strip() or None
    anchors = check_anchors(root, note)
    drift = [a for a in anchors if a["status"] != "ok"]

    live = nid in lc["live"]
    replaced_by = lc["replaced"].get(nid, [])

    binding = live and source in ("user", "document") and not any(
        a["status"] == "missing" for a in anchors)

    banners = []
    if not live:
        kinds = ", ".join(f"{k} by {r}" for r, k in replaced_by)
        banners.append(f"NOT IN FORCE — {kinds}")
    if source == "derived":
        banners.append("WORKING ASSUMPTION — inferred, not stated by the user. "
                       "Re-verify before acting on it.")
    if source is None:
        banners.append("NO PROVENANCE — treat as a working assumption.")
    for a in drift:
        if a["status"] == "missing":
            banners.append(f"ANCHOR MISSING — {a['detail']}. What this rests on is gone.")
        else:
            banners.append(f"ANCHOR DRIFTED — {a['detail']} changed since this was "
                           f"written. Verify before relying on it.")

    return {"id": nid, "title": note.stem, "type": note.type, "live": live,
            "source": source, "binding": binding, "anchors": anchors,
            "replaced_by": replaced_by, "banners": banners}
