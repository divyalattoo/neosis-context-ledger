"""
indexer.py — walk the vault, resolve links, emit .brain/graph.json.

Claude cannot traverse [[wikilinks]] cheaply: each hop is a Glob plus a Read,
and it gives up or guesses before it gets anywhere useful. The graph resolves
every link to an id once, so traversal becomes a single read of one file.

Edges are typed, because not all links mean the same thing. An `up` edge is
structural; a body wikilink is associative; an `attachments` edge points at an
input a task was built from. Retrieval weights them differently.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from brain_core import Note, Vault, WIKILINK_RE, parse_task_items

FRONTMATTER_LINK_FIELDS = {
    "up": "up",
    "supersedes": "supersedes",
    "task": "task",
    "asserts": "asserts",
}


def _resolve(v: Vault, target: str) -> str | None:
    """Resolve a link target (stem, id, or id#anchor) to a note id."""
    t = str(target).strip().strip("[]").split("|")[0].split("#")[0].strip()
    if not t:
        return None
    if t in v.by_id:
        return t
    n = v.by_stem.get(t)
    return n.id if n else None


def build_graph(v: Vault) -> dict[str, Any]:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    unresolved: list[dict] = []

    for n in v.notes:
        if not n.id:
            continue
        headings = re.findall(r"^##\s+(.+)$", n.body, re.M)
        nodes[n.id] = {
            "id": n.id,
            "path": str(n.path.relative_to(v.root).as_posix()),
            "title": n.stem,
            "type": n.type,
            "project": n.project,
            "created": n.fm.get("created"),
            "updated": n.fm.get("updated"),
            "tags": n.fm.get("tags") or [],
            "aliases": n.fm.get("aliases") or [],
            "headings": headings,
            "words": len(n.body.split()),
            "frozen": n.type in ("blueprint", "decision", "design"),
        }

    def add(src: str, raw: str, kind: str) -> None:
        tgt = _resolve(v, raw)
        if tgt and tgt != src:
            edges.append({"from": src, "to": tgt, "kind": kind})
        elif not tgt:
            unresolved.append({"from": src, "target": str(raw), "kind": kind})

    for n in v.notes:
        if not n.id:
            continue
        for fld, kind in FRONTMATTER_LINK_FIELDS.items():
            val = n.fm.get(fld)
            if val:
                add(n.id, str(val), kind)
        for lst in ("valid_for_refs", "related"):
            for item in (n.fm.get(lst) or []):
                add(n.id, str(item), "related")
        for target in set(WIKILINK_RE.findall(n.body)):
            add(n.id, target, "wikilink")
        if n.type == "task":
            for item in parse_task_items(n.path, n.body):
                for att in item.as_list("attachments"):
                    add(n.id, att, "attachment")
                crit = item.get("criterion")
                if crit:
                    add(n.id, str(crit), "criterion")

    # tags as soft edges between notes sharing a tag
    by_tag: dict[str, list[str]] = {}
    for nid, node in nodes.items():
        for t in node["tags"]:
            by_tag.setdefault(str(t), []).append(nid)
    for tag, ids in by_tag.items():
        if 1 < len(ids) <= 12:  # a tag on everything carries no signal
            for i, a in enumerate(ids):
                for b in ids[i + 1:]:
                    edges.append({"from": a, "to": b, "kind": "tag", "tag": tag})

    linked = {e["from"] for e in edges} | {e["to"] for e in edges}
    orphans = [nid for nid, nd in nodes.items()
               if nid not in linked and nd["type"] != "project"]

    return {
        "nodes": nodes,
        "edges": edges,
        "unresolved": unresolved,
        "orphans": orphans,
        "counts": {"nodes": len(nodes), "edges": len(edges),
                   "unresolved": len(unresolved), "orphans": len(orphans)},
    }


def adjacency(graph: dict) -> dict[str, set[str]]:
    adj: dict[str, set[str]] = {nid: set() for nid in graph["nodes"]}
    for e in graph["edges"]:
        adj.setdefault(e["from"], set()).add(e["to"])
        adj.setdefault(e["to"], set()).add(e["from"])
    return adj


def hops_from(graph: dict, seeds: set[str], max_hops: int = 2) -> dict[str, int]:
    """BFS hop distance from a seed set."""
    adj = adjacency(graph)
    dist = {s: 0 for s in seeds if s in graph["nodes"]}
    frontier = set(dist)
    for h in range(1, max_hops + 1):
        nxt: set[str] = set()
        for nid in frontier:
            for nb in adj.get(nid, ()):
                if nb not in dist:
                    dist[nb] = h
                    nxt.add(nb)
        frontier = nxt
        if not frontier:
            break
    return dist


def write_graph(root: Path, graph: dict) -> Path:
    out = root / ".brain" / "graph.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(graph, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def load_graph(root: Path) -> dict:
    p = root / ".brain" / "graph.json"
    if not p.exists():
        raise SystemExit("no graph — run: brain.py index")
    return json.loads(p.read_text(encoding="utf-8"))
