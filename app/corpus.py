"""Load markdown policy/regulation files and split them into article chunks.

Each `## مادة N: title` heading starts a chunk. Chunk ids look like
`store/returns#3`, which is also the citation shown to the user.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_ARTICLE = re.compile(r"^##\s*(?:مادة|المادة)\s*(\d+)\s*[:：]?\s*(.*)$")


@dataclass(frozen=True)
class Chunk:
    id: str
    doc: str
    article: int
    title: str
    doc_title: str
    text: str


def split_markdown(doc: str, content: str) -> list[Chunk]:
    doc_title, chunks = doc, []
    current: tuple[int, str] | None = None
    buf: list[str] = []

    def flush() -> None:
        if current is not None:
            body = "\n".join(buf).strip()
            chunks.append(Chunk(f"{doc}#{current[0]}", doc, current[0], current[1], doc_title, body))

    for line in content.splitlines():
        if line.startswith("# "):
            doc_title = line[2:].strip()
            continue
        m = _ARTICLE.match(line)
        if m:
            flush()
            current, buf = (int(m.group(1)), m.group(2).strip()), []
        elif current is not None:
            buf.append(line)
    flush()
    return chunks


def load_dir(root: Path) -> list[Chunk]:
    """Load every *.md under root; doc id = relative path without suffix."""
    chunks: list[Chunk] = []
    for path in sorted(root.rglob("*.md")):
        doc = path.relative_to(root).with_suffix("").as_posix()
        chunks.extend(split_markdown(doc, path.read_text(encoding="utf-8")))
    return chunks
