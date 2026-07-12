from __future__ import annotations

import base64
import os
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Iterable

import fitz
from PIL import Image, ImageOps


TEXT_THRESHOLD = int(os.getenv("PDF_TEXT_THRESHOLD", "80"))
MAX_VISION_PAGES = int(os.getenv("MAX_VISION_PAGES", "8"))
MAX_IMAGE_SIDE = int(os.getenv("MAX_IMAGE_SIDE", "1500"))
JPEG_QUALITY = int(os.getenv("VISION_JPEG_QUALITY", "78"))


@dataclass
class VisionPage:
    document: str
    page: int
    data_uri: str
    reason: str = "image-only or low-text page"


@dataclass
class ParsedDocument:
    name: str
    text: str
    pages: int
    text_pages: int = 0
    vision_pages: int = 0
    page_modes: list[str] = field(default_factory=list)


@dataclass
class ParseBundle:
    text: str
    documents: list[ParsedDocument]
    vision_pages: list[VisionPage]

    @property
    def total_pages(self) -> int:
        return sum(item.pages for item in self.documents)

    @property
    def text_page_count(self) -> int:
        return sum(item.text_pages for item in self.documents)

    @property
    def vision_page_count(self) -> int:
        return sum(item.vision_pages for item in self.documents)


def _image_to_data_uri(image: Image.Image) -> str:
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _pixmap_to_image(pixmap: fitz.Pixmap) -> Image.Image:
    mode = "RGBA" if pixmap.alpha else "RGB"
    image = Image.frombytes(mode, [pixmap.width, pixmap.height], pixmap.samples)
    return image.convert("RGB")


def _read_pdf(file_bytes: bytes, name: str, vision_budget: int) -> tuple[ParsedDocument, list[VisionPage]]:
    document = fitz.open(stream=file_bytes, filetype="pdf")
    sections: list[str] = []
    vision: list[VisionPage] = []
    modes: list[str] = []
    text_pages = 0

    for index, page in enumerate(document, start=1):
        text = page.get_text("text", sort=True).strip()
        marker = f"--- Document: {name} | Page {index} ---"

        if len(text) >= TEXT_THRESHOLD:
            sections.append(f"{marker}\n{text}")
            text_pages += 1
            modes.append("embedded text")
            continue

        sections.append(
            f"{marker}\n[Image-only or low-text page. Read this page from the attached page image. Do not infer findings from raw diagnostic imagery; only transcribe and organise visible report text.]"
        )
        modes.append("vision")
        if len(vision) < vision_budget:
            pixmap = page.get_pixmap(matrix=fitz.Matrix(1.7, 1.7), alpha=False)
            image = _pixmap_to_image(pixmap)
            vision.append(VisionPage(name, index, _image_to_data_uri(image)))

    parsed = ParsedDocument(
        name=name,
        text="\n\n".join(sections),
        pages=len(document),
        text_pages=text_pages,
        vision_pages=len(vision),
        page_modes=modes,
    )
    document.close()
    return parsed, vision


def _read_text(file_bytes: bytes, name: str) -> ParsedDocument:
    text = file_bytes.decode("utf-8", errors="replace").strip()
    return ParsedDocument(
        name=name,
        text=f"--- Document: {name} | Page 1 ---\n{text}",
        pages=1,
        text_pages=1,
        vision_pages=0,
        page_modes=["text"],
    )


def _read_image(file_bytes: bytes, name: str) -> tuple[ParsedDocument, VisionPage]:
    image = Image.open(BytesIO(file_bytes))
    page = VisionPage(document=name, page=1, data_uri=_image_to_data_uri(image), reason="uploaded image")
    parsed = ParsedDocument(
        name=name,
        text=(
            f"--- Document: {name} | Page 1 ---\n"
            "[Uploaded image. Transcribe visible medical-report text only. Do not diagnose from photographs, scans, ultrasound frames, pathology microscopy, or other raw diagnostic imagery.]"
        ),
        pages=1,
        text_pages=0,
        vision_pages=1,
        page_modes=["vision"],
    )
    return parsed, page


def parse_uploaded_files(uploaded_files: Iterable) -> ParseBundle:
    parsed: list[ParsedDocument] = []
    vision_pages: list[VisionPage] = []

    for uploaded in uploaded_files:
        suffix = Path(uploaded.name).suffix.lower()
        raw = uploaded.getvalue()
        remaining = max(MAX_VISION_PAGES - len(vision_pages), 0)

        if suffix == ".pdf":
            item, pages = _read_pdf(raw, uploaded.name, remaining)
            parsed.append(item)
            vision_pages.extend(pages)
        elif suffix in {".txt", ".md"}:
            parsed.append(_read_text(raw, uploaded.name))
        elif suffix in {".png", ".jpg", ".jpeg", ".webp"}:
            if remaining <= 0:
                raise ValueError(f"Vision page limit reached before {uploaded.name}. Reduce the number of image pages.")
            item, page = _read_image(raw, uploaded.name)
            parsed.append(item)
            vision_pages.append(page)
        else:
            raise ValueError(
                f"Unsupported file type: {uploaded.name}. Upload PDF, TXT, MD, PNG, JPG, JPEG, or WEBP."
            )

    combined = "\n\n".join(item.text for item in parsed)
    return ParseBundle(text=combined, documents=parsed, vision_pages=vision_pages)
