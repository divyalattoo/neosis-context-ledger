"""
retriever.py — vector entry, graph expansion, weighted scoring, context bundle.

The pattern is: embeddings find a way in, the graph decides what comes with it.
Similarity alone returns notes that read alike; the graph returns notes that are
actually connected to the one you found, which is usually what you wanted.

Two rules the scoring does not get a vote on:

  Frozen artifacts for the active project are always included. If a blueprint
  or decision can be dropped by a similarity threshold, it will be, and the
  session will proceed on a pattern it invented instead.

  Every bundle carries a manifest: what was included, why, at what score, and
  what was left out. Without it you are trusting an opaque number about what
  the model saw — which is the position this vault exists to get out of.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

import numpy as np

from brain_core import Vault, Note, now_iso
from indexer import load_graph, hops_from
from embedder import Embedder, load_store

DEFAULT_WEIGHTS = {
    "cosine": 1.0,
    "hop": 0.5,
    "recency": 0.2,
    "project": 0.4,
    "hub": 0.3,
}


def _recency(updated: str | None, half_life_days: float = 120.0) -> float:
    if not updated:
        return 0.0
    try:
        t = datetime.datetime.strptime(str(updated), "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return 0.0
    age = (datetime.datetime.now() - t).days
    return float(0.5 ** (max(age, 0) / half_life_days))


def search(root: Path, query: str, k: int = 8, hops: int = 2,
           project: str | None = None, qv: Any = None,
           weight_override: dict[str, float] | None = None) -> dict[str, Any]:
    """`qv` and `weight_override` exist for the tuner: a weight sweep runs the
    same query hundreds of times, and re-encoding it each pass would dominate
    the runtime while changing nothing."""
    v = Vault.load(root)
    cfg = v.cfg
    weights = {**DEFAULT_WEIGHTS, **(cfg.get("retrieval", {}).get("weights") or {})}
    if weight_override:
        weights = {**weights, **weight_override}
    graph = load_graph(root)
    vecs, meta, backend = load_store(root)

    if len(meta) == 0:
        return {"query": query, "backend": backend, "candidates": [], "seeds": [],
                "weights": weights, "note": "index is empty"}

    if qv is None:
        qv = Embedder().encode([query])[0]
    sims = vecs @ qv

    order = np.argsort(-sims)[: max(k * 4, k)]
    seen: dict[str, float] = {}
    seed_chunks: list[dict] = []
    for i in order:
        rec = meta[int(i)]
        nid = rec["note_id"]
        s = float(sims[int(i)])
        if nid not in seen:
            seen[nid] = s
            seed_chunks.append({**rec, "cosine": round(s, 4)})
        if len(seen) >= k:
            break

    dist = hops_from(graph, set(seen), max_hops=hops)

    candidates: list[dict] = []
    for nid, hop in dist.items():
        node = graph["nodes"].get(nid)
        if not node:
            continue
        if node["type"] in set(cfg.get("check", {}).get("exclude_from_retrieval") or []):
            continue
        cos = seen.get(nid, 0.0)
        rec = _recency(node.get("updated"))
        same_proj = 1.0 if (project and node.get("project") == project) else 0.0
        hub = 1.0 if node["type"] in ("project", "index") else 0.0
        score = (weights["cosine"] * cos
                 + weights["hop"] * (1.0 / (1.0 + hop))
                 + weights["recency"] * rec
                 + weights["project"] * same_proj
                 + weights["hub"] * hub)
        candidates.append({
            "id": nid, "title": node["title"], "path": node["path"],
            "type": node["type"], "project": node.get("project"),
            "score": round(score, 4), "hop": hop,
            "why": {
                "cosine": round(cos, 4), "hop": hop,
                "recency": round(rec, 3),
                "same_project": bool(same_proj), "hub": bool(hub),
            },
        })

    candidates.sort(key=lambda c: -c["score"])
    return {"query": query, "backend": backend, "weights": weights,
            "seeds": seed_chunks, "candidates": candidates}


def bundle(root: Path, query: str, project: str | None = None,
           k: int = 8, hops: int = 2, limit: int = 12,
           char_budget: int = 60000) -> str:
    v = Vault.load(root)
    res = search(root, query, k=k, hops=hops, project=project)

    included: list[tuple[Note, str, dict | None]] = []
    seen_ids: set[str] = set()

    def add(note: Note, reason: str, why: dict | None = None) -> None:
        if note.id and note.id not in seen_ids:
            seen_ids.add(note.id)
            included.append((note, reason, why))

    # Unconditional layer — never subject to a score.
    if project:
        hub = v.project_hub(project)
        if hub:
            add(hub, "project hub — loaded unconditionally")
        for fz in sorted(v.frozen_for(project), key=lambda n: str(n.fm.get("created"))):
            add(fz, f"frozen {fz.type} — loaded unconditionally")
        tn = v.task_note(project)
        if tn:
            add(tn, "task note — loaded unconditionally")

    unconditional = len(included)

    for c in res["candidates"]:
        if len(included) >= limit + unconditional:
            break
        n = v.by_id.get(c["id"])
        if n:
            add(n, f"retrieved (score {c['score']}, {c['hop']} hop)", c["why"])

    out: list[str] = []
    out.append(f"# Context bundle — {query}")
    out.append("")
    out.append(f"Generated {now_iso()} · backend `{res['backend']}`"
               + (f" · project `{project}`" if project else ""))
    out.append("")

    out.append("## Manifest")
    out.append("")
    out.append("| note | type | why | score |")
    out.append("|---|---|---|---|")
    for n, reason, why in included:
        sc = f"{why['cosine']}" if why else "—"
        out.append(f"| [[{n.stem}]] | {n.type} | {reason} | {sc} |")
    out.append("")

    excluded_types = sorted(set(v.cfg.get("check", {}).get("exclude_from_retrieval") or []))
    dropped = [c for c in res["candidates"] if c["id"] not in seen_ids]
    out.append(f"Excluded by type: {', '.join(excluded_types) or 'none'}. "
               f"Ranked but not included: {len(dropped)}.")
    if dropped[:5]:
        out.append("Next below the cut: " + ", ".join(f"{d['title']} ({d['score']})"
                                                      for d in dropped[:5]) + ".")
    out.append("")
    out.append("Weights: " + ", ".join(f"{k}={v_}" for k, v_ in res["weights"].items()) + ".")
    out.append("")

    out.append("## Link structure")
    out.append("")
    graph = load_graph(root)
    for e in graph["edges"]:
        if e["from"] in seen_ids and e["to"] in seen_ids:
            a = graph["nodes"][e["from"]]["title"]
            b = graph["nodes"][e["to"]]["title"]
            out.append(f"- {a} --{e['kind']}--> {b}")
    out.append("")

    out.append("## Notes")
    out.append("")
    used = 0
    for n, reason, _ in included:
        body = n.body.strip()
        if used + len(body) > char_budget:
            body = body[: max(0, char_budget - used)] + "\n\n*[truncated — char budget reached]*"
        used += len(body)
        out.append(f"### {n.stem}  ·  `{n.type}`  ·  id {n.id}")
        out.append(f"*{reason}*")
        out.append("")
        out.append(body)
        out.append("")
        if used >= char_budget:
            out.append("*[bundle truncated — remaining notes listed in manifest only]*")
            break

    return "\n".join(out)
