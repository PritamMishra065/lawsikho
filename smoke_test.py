"""Check conversion primitives using a generated PDF; no user manuscript required."""
import io
import zipfile
from xml.etree import ElementTree

import fitz

from app import cover_jpeg, extract, filtered_pages, make_epub


def main():
    doc = fitz.open()
    for i in range(3):
        page = doc.new_page()
        page.insert_text((70, 70), "Sample Book")
        page.insert_text((70, 120), f"Chapter {i + 1}")
        page.insert_text((70, 150), "A sample paragraph about publishing. " * 15)
    pdf = doc.tobytes()
    doc.close()
    pages, images = extract(pdf)
    assert len(pages) == 3 and images == 0
    cover = cover_jpeg("Sample Book", "Test Author")
    epub_bytes, count = make_epub(filtered_pages(pages), "Sample Book", "Test Author", "en", cover)
    with zipfile.ZipFile(io.BytesIO(epub_bytes)) as epub:
        assert epub.testzip() is None
        assert epub.namelist()[0] == "mimetype"
        assert count >= 1
        ElementTree.fromstring(epub.read("OEBPS/content.opf"))
        ElementTree.fromstring(epub.read("OEBPS/nav.xhtml"))
        for name in epub.namelist():
            if name.endswith(".xhtml"):
                ElementTree.fromstring(epub.read(name))
    print("PASS: PDF extraction, cover, EPUB ZIP integrity and XML parsing")


if __name__ == "__main__":
    main()
