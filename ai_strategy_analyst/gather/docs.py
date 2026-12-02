"""Read a folder of user documents into Source records. Text, Markdown, HTML, and PDF."""
from __future__ import annotations

from pathlib import Path

from ..context import Source
from .search import extract_text


def read_documents(folder: str | None, start_index: int = 1) -> list[Source]:
    if not folder:
        return []
    root = Path(folder)
    if not root.exists():
        raise FileNotFoundError(f"Docs folder not found: {folder}")
    sources: list[Source] = []
    files = [p for p in sorted(root.rglob("*")) if p.is_file() and not p.name.startswith(".")]
    for path in files:
        text = _read_one(path)
        if not text:
            continue
        n = start_index + len(sources)
        sources.append(Source(
            id=f"D{n:03d}", title=path.name, url=path.resolve().as_uri(), text=text, kind="doc",
        ))
    return sources


def _read_one(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md", ".markdown", ".csv"}:
        return path.read_text(encoding="utf-8", errors="replace")[:20000]
    if suffix in {".html", ".htm"}:
        return extract_text(path.read_text(encoding="utf-8", errors="replace"), max_chars=20000)
    if suffix == ".pdf":
        return _read_pdf(path)
    return ""


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Reading PDF documents needs the pypdf package.") from exc
    reader = PdfReader(str(path))
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts)[:20000]
