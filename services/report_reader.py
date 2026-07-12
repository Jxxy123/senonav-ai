from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import fitz


@dataclass
class ParsedDocument:
    name: str
    text: str
    pages: int


def _read_pdf(file_bytes: bytes, name: str) -> ParsedDocument:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    sections: list[str] = []
    for index, page in enumerate(doc, start=1):
        text = page.get_text("text").strip()
        sections.append(f"--- Document: {name} | Page {index} ---\n{text}")
    return ParsedDocument(name=name, text="\n\n".join(sections), pages=len(doc))


def _read_text(file_bytes: bytes, name: str) -> ParsedDocument:
    text = file_bytes.decode("utf-8", errors="replace").strip()
    return ParsedDocument(
        name=name,
        text=f"--- Document: {name} | Page 1 ---\n{text}",
        pages=1,
    )


def parse_uploaded_files(uploaded_files: Iterable) -> tuple[str, list[ParsedDocument]]:
    parsed: list[ParsedDocument] = []
    for uploaded in uploaded_files:
        suffix = Path(uploaded.name).suffix.lower()
        raw = uploaded.getvalue()
        if suffix == ".pdf":
            parsed.append(_read_pdf(raw, uploaded.name))
        elif suffix in {".txt", ".md"}:
            parsed.append(_read_text(raw, uploaded.name))
        else:
            raise ValueError(f"Unsupported file type: {uploaded.name}. Upload PDF, TXT, or MD.")

    combined = "\n\n".join(item.text for item in parsed)
    return combined, parsed
