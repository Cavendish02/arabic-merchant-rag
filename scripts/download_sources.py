"""Download public regulation sources listed in data/sources.toml into data/raw/.

Skips any source without a verified URL. Writes data/raw/manifest.json with the
sha256 of each file so eval results can be tied to an exact source version.
Converting the files into data/corpus/regs/*.md article chunks is a separate
step (week 2), reviewed by hand.

    python scripts/download_sources.py
"""

from __future__ import annotations

import hashlib
import json
import sys
import tomllib
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"


def main() -> int:
    sources = tomllib.loads((ROOT / "data" / "sources.toml").read_text(encoding="utf-8"))["source"]
    RAW.mkdir(parents=True, exist_ok=True)
    manifest, skipped = [], []
    for s in sources:
        if not (s.get("url") and s.get("verified")):
            skipped.append(s["id"])
            continue
        req = urllib.request.Request(s["url"], headers={"User-Agent": "arabic-merchant-rag/0.0 (research)"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read()
            ctype = resp.headers.get_content_type()
        ext = ".pdf" if "pdf" in ctype else ".html"
        path = RAW / f"{s['id']}{ext}"
        path.write_bytes(body)
        manifest.append({
            "id": s["id"], "url": s["url"], "file": path.name, "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        })
        print(f"ok   {s['id']} -> {path.name} ({len(body)} bytes)")
    (RAW / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    for sid in skipped:
        print(f"skip {sid}: no verified URL in data/sources.toml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
