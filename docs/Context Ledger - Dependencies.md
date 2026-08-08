---
id: 20260808002444
type: documentation
project: context-ledger
created: 2026-08-08T00:24:44
updated: 2026-08-08T00:24:44
aliases: []
tags: []
up: "[[hub-context-ledger]]"
---

# Context Ledger — Dependencies

Three packages, split so that failure in one layer does not disable the other.

## Runtime

| Package | Version | Layer | Purpose | Gotchas |
|---------|---------|-------|---------|---------|
| `pyyaml` | >= 6.0 | Truth | Frontmatter parsing | Deserialises bare timestamps into datetime objects; `brain_core._normalize` renders them back to ISO strings so validation sees what the file says rather than Python's repr |
| `numpy` | >= 1.24 | Retrieval | Vector storage and cosine similarity | None |
| `fastembed` | >= 0.3 | Retrieval | ONNX text embedding | First use downloads roughly 50MB; needs network; fails behind a restrictive proxy. Pulls `onnxruntime`, `huggingface-hub`, `httpx` |

## Standard library only

`indexer.py` and the hooks use nothing beyond the standard library. The hooks
deliberately avoid importing the vault tools directly, invoking `brain.py` as a
subprocess instead, so a broken import cannot take the session down.

## Platform requirements

| Requirement | Reason |
|-------------|--------|
| Python 3.9+ | `from __future__ import annotations` with modern union syntax; dataclasses |
| No shell-specific calls | Timestamp generation is `python -c`, not `date`, so the protocol works on Windows |

## Known installation problems

**Externally-managed environment.** macOS and Debian system Python refuse pip
installs. Either pass `--break-system-packages` or, better, use a virtual
environment.

**Proxy blocking the model download.** `fastembed` fetches from Hugging Face on
first use. Behind a SOCKS proxy this surfaces as an `httpx.ProxyError` or a
missing `socksio` package. This was encountered during development and is the
reason the layers are separated: the verification machinery does not depend on it.

**No silent fallback encoder.** There is deliberately no hash-based stand-in. It
would return plausible-looking nonsense, and a retrieval layer that quietly stops
working is worse than one that refuses to start.

## Verifying

```bash
python tools/brain.py doctor
```

Reports each package, the layer it serves, and what stops working if it is
missing. It exits non-zero only when `pyyaml` is absent or the vault cannot be
found, because a missing retrieval dependency is a degraded install rather than a
broken one.
