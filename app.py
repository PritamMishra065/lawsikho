"""Turn a text PDF into a Kindle submission bundle. No uploads are retained."""

from __future__ import annotations

import html
import io
import json
import re
import textwrap
import uuid
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

import fitz
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from PIL import Image, ImageDraw, ImageFont

app = FastAPI(title="Kindle Ready", docs_url=None, redoc_url=None)
MAX_BYTES = 25 * 1024 * 1024
MAX_PAGES = 300


@app.get("/", response_class=HTMLResponse)
def home():
    return Path(__file__).with_name("index.html").read_text(encoding="utf-8")


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/sample.pdf")
def sample_manuscript():
    return FileResponse(
        Path(__file__).with_name("sample-manuscript.pdf"),
        media_type="application/pdf",
        filename="sample-manuscript.pdf",
    )


def clean(value: str, limit: int) -> str:
    return re.sub(r"\s+", " ", value).strip()[:limit]


def extract(pdf_bytes: bytes):
    try:
        document = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise HTTPException(422, "This file is not a readable PDF.") from exc
    try:
        if document.needs_pass:
            raise HTTPException(422, "Remove the PDF password before uploading.")
        if not 1 <= len(document) <= MAX_PAGES:
            raise HTTPException(422, f"PDF must have 1–{MAX_PAGES} pages.")
        pages = []
        image_pages = 0
        for page in document:
            blocks = page.get_text("blocks", sort=True)
            paragraphs = []
            for block in blocks:
                if len(block) < 7 or block[6] != 0:
                    continue
                lines = [line.strip() for line in block[4].splitlines() if line.strip()]
                if not lines:
                    continue
                merged = " ".join(lines)
                merged = re.sub(r"(?<=\w)- (?=\w)", "", merged)
                paragraphs.append(clean(merged, 5000))
            if page.get_images():
                image_pages += 1
            pages.append(paragraphs)
        return pages, image_pages
    finally:
        document.close()


def filtered_pages(pages):
    # Drop only short lines repeated at the same edge of several pages.
    edges = Counter()
    for page in pages:
        for item in (page[:1] + page[-1:]):
            if item and len(item) < 90:
                edges[item] += 1
    repeated = {line for line, count in edges.items() if count >= 3 and count >= len(pages) * .5}
    result = []
    for page in pages:
        result.append([p for i, p in enumerate(page)
                       if not ((i == 0 or i == len(page) - 1) and p in repeated)
                       and not (len(p) < 6 and re.fullmatch(r"\d+", p))])
    return result


def section_title(paragraph, index):
    if len(paragraph) > 95 or len(paragraph) < 3:
        return False
    return bool(re.match(r"^(chapter|part|section)\s+\w+", paragraph, re.I)) or (
        index > 0 and bool(re.match(r"^\d+(?:\.\d+)*[. ]+\S", paragraph))
    )


def cover_jpeg(title, author):
    image = Image.new("RGB", (1600, 2560), "#152235")
    draw = ImageDraw.Draw(image)
    draw.rectangle((115, 130, 1485, 2430), outline="#c8a96e", width=5)
    draw.rectangle((170, 180, 1430, 195), fill="#c8a96e")
    font_path = "C:/Windows/Fonts/georgia.ttf" if Path("C:/Windows/Fonts/georgia.ttf").exists() else "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
    try:
        title_font = ImageFont.truetype(font_path, 94)
        author_font = ImageFont.truetype(font_path, 49)
    except OSError:
        title_font = author_font = ImageFont.load_default()
    lines = textwrap.wrap(title, 19, break_long_words=True)[:7]
    y = 850 - len(lines) * 65
    for line in lines:
        draw.text((800, y), line, font=title_font, anchor="mm", fill="#ffffff")
        y += 125
    draw.line((420, 1760, 1180, 1760), fill="#c8a96e", width=4)
    for i, line in enumerate(textwrap.wrap(author, 32)[:3]):
        draw.text((800, 1840 + i * 70), line, font=author_font, anchor="mm", fill="#e4d5b8")
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90, optimize=True)
    return out.getvalue()


def make_epub(pages, title, author, language, cover):
    book_id = str(uuid.uuid4())
    sections = []
    current = []
    heading = "Book"
    for page in pages:
        for paragraph in page:
            if section_title(paragraph, len(current)) and current:
                sections.append((heading, current))
                current = []
                heading = paragraph
            elif section_title(paragraph, len(current)) and not current:
                heading = paragraph
            else:
                current.append(paragraph)
    if current:
        sections.append((heading, current))
    if not sections:
        raise HTTPException(422, "No usable text found. For scanned or illustrated PDFs, use the original PDF in KDP or run OCR first.")

    def x(s):
        return html.escape(s, quote=True)

    nav = "".join(f'<li><a href="section{i}.xhtml">{x(h)}</a></li>' for i, (h, _) in enumerate(sections, 1))
    manifest = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                '<item id="cover" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>',
                '<item id="css" href="style.css" media-type="text/css"/>']
    spine = []
    data = io.BytesIO()
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("OEBPS/style.css", "body{font-family:serif;line-height:1.5}h1{margin:1.5em 0 1em}p{margin:0 0 1em;text-indent:0}")
        z.writestr("OEBPS/cover.jpg", cover)
        z.writestr("OEBPS/nav.xhtml", f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>Contents</title></head><body><nav epub:type="toc" id="toc"><h1>Contents</h1><ol>{nav}</ol></nav></body></html>')
        for i, (heading, paragraphs) in enumerate(sections, 1):
            filename = f"section{i}.xhtml"
            manifest.append(f'<item id="s{i}" href="{filename}" media-type="application/xhtml+xml"/>')
            spine.append(f'<itemref idref="s{i}"/>')
            body = "".join(f"<p>{x(p)}</p>" for p in paragraphs)
            z.writestr(f"OEBPS/{filename}", f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{x(language)}"><head><title>{x(heading)}</title><link rel="stylesheet" href="style.css" type="text/css"/></head><body><h1>{x(heading)}</h1>{body}</body></html>')
        opf = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="{x(language)}">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:{book_id}</dc:identifier><dc:title>{x(title)}</dc:title><dc:creator>{x(author)}</dc:creator><dc:language>{x(language)}</dc:language><meta property="dcterms:modified">{modified}</meta></metadata>
<manifest>{''.join(manifest)}</manifest><spine>{''.join(spine)}</spine></package>'''
        z.writestr("OEBPS/content.opf", opf)
    return data.getvalue(), len(sections)


@app.post("/api/convert")
async def convert(
    pdf: UploadFile = File(...), title: str = Form(...), author: str = Form(...),
    description: str = Form(""), keywords: str = Form(""), language: str = Form("en"),
    rights: str = Form(""), ai_content: str = Form(""),
):
    if rights != "yes":
        raise HTTPException(422, "Confirm you have publishing rights to this PDF.")
    title, author = clean(title, 180), clean(author, 120)
    description, keywords = clean(description, 4000), clean(keywords, 500)
    if not title or not author:
        raise HTTPException(422, "Title and author are required.")
    if language not in {"en", "fr", "de", "it", "pt", "es", "ca", "gl", "eu"}:
        raise HTTPException(422, "Choose a supported language.")
    if ai_content not in {"none", "assisted", "generated"}:
        raise HTTPException(422, "Select the AI content disclosure that applies.")
    data = await pdf.read(MAX_BYTES + 1)
    await pdf.close()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "PDF exceeds the 25 MB demo limit.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(422, "Upload a PDF file.")
    pages, image_pages = extract(data)
    pages = filtered_pages(pages)
    text_chars = sum(len(p) for page in pages for p in page)
    if text_chars < 200:
        raise HTTPException(422, "Too little extractable text. This appears scanned or image based; OCR it first or upload the original PDF to KDP.")
    cover = cover_jpeg(title, author)
    epub, sections = make_epub(pages, title, author, language, cover)
    warnings = []
    if image_pages:
        warnings.append(f"{image_pages} page(s) contain images. Images and complex tables are not copied into the text EPUB. Compare the original PDF with the EPUB preview; use the original PDF for layout critical content.")
    warnings.append("Check headings, footnotes, reading order, and line breaks in Kindle Previewer before submission.")
    metadata = {"title": title, "author": author, "description": description, "keywords": keywords,
                "language": language, "ai_content": ai_content, "pages": len(pages),
                "sections": sections, "image_pages": image_pages, "warnings": warnings}
    checklist = f"""KINDLE SUBMISSION CARD
Title: {title}
Author: {author}
Language: {language}
Description: {description}
Keyword ideas: {keywords}
AI content selection: {ai_content} (answer KDP's question according to your actual process)

1. Open https://kdp.amazon.com/ and sign in to your own publisher account.
2. Bookshelf > Create > Kindle eBook. Enter the book details and verify publishing rights.
3. Upload book.epub and cover.jpg. Preview on phone, tablet and e-reader; correct source if needed.
4. Complete accessibility, AI disclosure, territories, categories, royalties and pricing truthfully.
5. Review all three KDP pages and click Publish Your Kindle eBook. Record submission time and status.

Warnings:
""" + "\n".join(f"- {w}" for w in warnings)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("book.epub", epub)
        z.writestr("cover.jpg", cover)
        z.writestr("submission-card.txt", checklist)
        z.writestr("conversion-report.json", json.dumps(metadata, indent=2, ensure_ascii=False))
    return Response(out.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="kindle-submission.zip"',
                             "Cache-Control": "no-store"})
