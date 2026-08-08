"""
embedder.py — chunk notes, embed them, store vectors. Incremental.

Chunking is at H2 boundaries plus one whole-note chunk. Section-level chunks
make a specific passage findable; the whole-note chunk keeps a short note that
has no H2 headings from being invisible.

Storage is a flat .npz plus brute-force cosine. At personal-vault scale that is
one matrix multiply — single-digit milliseconds. A vector database here would
be complexity bought against a problem that does not exist yet.

Re-embedding is skipped when a note's content hash is unchanged, so a normal
run touches only what you edited.

The backend used is recorded in the metadata and reported in every bundle
manifest. A retrieval is only as trustworthy as the embeddings behind it, so
that fact travels with the output rather than being assumed.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import numpy as np

from brain_core import Vault, Note

MODEL_NAME = "BAAI/bge-small-en-v1.5"
H2_RE = re.compile(r"^##\s+(.+)$", re.M)


def content_hash(n: Note) -> str:
    return hashlib.sha256(n.body.encode("utf-8")).hexdigest()[:16]


def chunk_note(n: Note, max_chars: int = 2000) -> list[dict[str, Any]]:
    """H2 sections plus a whole-note chunk."""
    body = n.body.strip()
    chunks: list[dict[str, Any]] = []
    title = n.stem

    whole = f"{title}\n\n{body}"
    chunks.append({"heading": "(whole note)", "text": whole[:max_chars]})

    matches = list(H2_RE.finditer(body))
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        section = body[start:end].strip()
        if not section:
            continue
        for j in range(0, len(section), max_chars):
            piece = section[j:j + max_chars]
            chunks.append({
                "heading": m.group(1).strip(),
                "text": f"{title} — {m.group(1).strip()}\n\n{piece}",
            })
    return chunks


class Embedder:
    """fastembed only. There is deliberately no silent fallback: a hash-based
    stand-in would return plausible-looking nonsense, and a retrieval layer
    that quietly stops working is worse than one that refuses to start."""

    def __init__(self, model_name: str = MODEL_NAME):
        try:
            from fastembed import TextEmbedding
        except ImportError:
            raise SystemExit(
                "embedding requires fastembed.  pip install fastembed\n"
                "(ONNX, ~50MB — no torch install needed)"
            )
        self.name = model_name
        self.model = TextEmbedding(model_name)

    def encode(self, texts: list[str]) -> np.ndarray:
        vecs = list(self.model.embed(texts))
        arr = np.array(vecs, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return arr / norms


def store_paths(root: Path) -> tuple[Path, Path, Path]:
    b = root / ".brain"
    return b / "vectors.npz", b / "chunks.json", b / "hashes.json"


def build(root: Path, force: bool = False) -> dict:
    v = Vault.load(root)
    exclude = set(v.cfg.get("check", {}).get("exclude_from_retrieval") or [])
    vec_path, meta_path, hash_path = store_paths(root)

    old_hashes = json.loads(hash_path.read_text()) if hash_path.exists() and not force else {}
    old_meta = json.loads(meta_path.read_text()) if meta_path.exists() and not force else []
    old_vecs = (np.load(vec_path)["v"] if vec_path.exists() and not force
                else np.zeros((0, 384), dtype=np.float32))

    keep_meta, keep_rows = [], []
    for i, rec in enumerate(old_meta):
        nid = rec["note_id"]
        note = v.by_id.get(nid)
        if note is None or note.type in exclude:
            continue
        if old_hashes.get(nid) == content_hash(note):
            keep_meta.append(rec)
            keep_rows.append(i)

    fresh_meta, fresh_texts = [], []
    new_hashes: dict[str, str] = {}
    for n in v.notes:
        if not n.id or n.type in exclude:
            continue
        h = content_hash(n)
        new_hashes[n.id] = h
        if old_hashes.get(n.id) == h and any(r["note_id"] == n.id for r in keep_meta):
            continue
        keep_meta = [r for r in keep_meta if r["note_id"] != n.id]
        for idx, ch in enumerate(chunk_note(n)):
            fresh_meta.append({
                "note_id": n.id,
                "chunk": idx,
                "heading": ch["heading"],
                "path": str(n.path.relative_to(root).as_posix()),
                "type": n.type,
                "project": n.project,
            })
            fresh_texts.append(ch["text"])

    kept_rows_set = {r["note_id"] for r in keep_meta}
    keep_idx = [i for i, rec in enumerate(old_meta) if rec["note_id"] in kept_rows_set]
    keep_meta = [old_meta[i] for i in keep_idx]
    kept_vecs = old_vecs[keep_idx] if len(keep_idx) else np.zeros((0, 384), dtype=np.float32)

    # Provenance carries forward. When nothing is re-embedded the store was
    # built by whatever ran last, and reporting the default here would claim a
    # backend that never touched these vectors.
    stored_backend = None
    if hash_path.exists():
        try:
            stored_backend = json.loads(hash_path.read_text()).get("__backend__")
        except (json.JSONDecodeError, OSError):
            stored_backend = None

    if fresh_texts:
        emb = Embedder()
        backend = emb.name
        new_vecs = emb.encode(fresh_texts)
        vecs = np.vstack([kept_vecs, new_vecs]) if len(kept_vecs) else new_vecs
    else:
        backend = stored_backend
        vecs = kept_vecs

    meta = keep_meta + fresh_meta
    np.savez_compressed(vec_path, v=vecs.astype(np.float32))
    meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    hash_path.write_text(json.dumps({
        "__backend__": backend or stored_backend or MODEL_NAME,
        **new_hashes,
    }, indent=2), encoding="utf-8")

    return {
        "notes": len({r["note_id"] for r in meta}),
        "chunks": len(meta),
        "reembedded": len(fresh_meta),
        "reused": len(keep_meta),
        "excluded_types": sorted(exclude),
        "backend": backend or stored_backend or MODEL_NAME,
    }


def load_store(root: Path) -> tuple[np.ndarray, list[dict], str]:
    vec_path, meta_path, hash_path = store_paths(root)
    if not vec_path.exists() or not meta_path.exists():
        raise SystemExit("no embeddings — run: brain.py embed")
    vecs = np.load(vec_path)["v"]
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    backend = MODEL_NAME
    if hash_path.exists():
        backend = json.loads(hash_path.read_text()).get("__backend__") or MODEL_NAME
    return vecs, meta, backend
