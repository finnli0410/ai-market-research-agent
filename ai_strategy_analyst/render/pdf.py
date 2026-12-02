"""Minimal PDF writer so a report can be saved without a native library."""
from __future__ import annotations


def markdown_to_pdf(markdown: str) -> bytes:
    lines: list[str] = []
    for raw in markdown.splitlines():
        text = raw.replace("**", "").replace("|", " ").replace("#", "").strip()
        if not text:
            lines.append("")
            continue
        while len(text) > 90:
            lines.append(text[:90])
            text = text[90:]
        lines.append(text)
    if not lines:
        lines = [""]
    page_size = 48
    pages = [lines[i:i + page_size] for i in range(0, len(lines), page_size)]
    objects: list[bytes] = []

    def add(data: str | bytes) -> int:
        blob = data if isinstance(data, bytes) else data.encode("latin-1", errors="replace")
        objects.append(blob)
        return len(objects)

    font_id = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    content_ids = []
    for page in pages:
        commands = ["BT", "/F1 9 Tf", "40 800 Td", "12 TL"]
        for line in page:
            commands.append("(" + _escape(line) + ") '")
        commands.append("ET")
        stream = "\n".join(commands).encode("latin-1", errors="replace")
        content_ids.append(add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"))
    page_ids = []
    for cid in content_ids:
        page_ids.append(add(
            f"<< /Type /Page /Parent PAGES /MediaBox [0 0 595 842] "
            f"/Contents {cid} 0 R /Resources << /Font << /F1 {font_id} 0 R >> >> >>"
        ))
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    pages_id = add(f"<< /Type /Pages /Count {len(page_ids)} /Kids [{kids}] >>")
    # Parent id is known only after the pages object is created. Patch page objects.
    for index, pid in enumerate(page_ids):
        objects[pid - 1] = objects[pid - 1].replace(b"/Parent PAGES", f"/Parent {pages_id} 0 R".encode())
    catalog_id = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>")
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, blob in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + blob + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        out += f"{offset:010d} 00000 n \n".encode()
    out += f"trailer << /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(out)


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
