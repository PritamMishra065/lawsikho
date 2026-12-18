# Kindle Ready · Design and cost rationale

## Goal and definition of done

Start with a finished text PDF and reach **submitted for publication** in Kindle Direct Publishing (KDP) within 120 minutes. Kindle Ready extracts and structures the supplied prose into a reflowable EPUB, creates a cover, and packages the files and metadata for submission. The assessor can try this with the built-in sample, then use a rights-cleared manuscript and a configured KDP account to complete the live submission. The endpoint of the timed workflow is **In Review** in the KDP Bookshelf. Amazon's review runs after submission.

## Flow

| Stage | Output | Estimated elapsed time |
| --- | --- | ---: |
| Enter details, upload, extract text, build cover and EPUB | ZIP bundle and warnings | 0–10 min |
| Compare with source in Kindle Previewer or Online Previewer and fix issues | Approved manuscript and cover | 10–30 min |
| Complete KDP details, rights, content, AI disclosure, territories, price, and submit | KDP **In Review** status | 30–60 min |
| Buffer for corrections or a slow upload | Target before 120 min | 60 min |

The timer starts with the first conversion request. Once the assessor sees **In Review** in the KDP Bookshelf, **Record KDP submission** stops the browser timer and displays the recorded time. The app records the publisher's confirmation. The KDP Bookshelf provides independent evidence of submission. The time budget assumes a configured KDP account and a text-heavy manuscript. Scanned, illustrated, or poorly structured PDFs can need additional preparation.

## Why this stack

| Choice | Reason and cost |
| --- | --- |
| FastAPI + a plain HTML page | One small Python service, no JavaScript build, database, queue, or separate frontend host. |
| PyMuPDF | Fast local text extraction with a page-by-page quality check. No per-page OCR or LLM charge for normal PDFs. |
| EPUB 3 ZIP assembled with the standard library | Reflowable text, navigation, and metadata in a KDP-supported format without a conversion SaaS. |
| Pillow cover | Local 1600 × 2560 JPEG in the recommended aspect ratio; no image generation API charge. |
| Render Blueprint | One Python web service, a health check, and a smoke test on every build. The free tier has no fixed compute charge within its allowance and spins down when idle. |
| Human KDP submission | The publisher owns account access and must confirm rights, disclosures, preview, and pricing. Avoids collecting Amazon credentials or brittle page automation. |

The local demo costs $0 in hosting and paid API fees. The workflow uses no LLM, OCR service, database, or object store. A free Render web service is sufficient for a small assessment deployment within its allowance. The trade-off is a cold start after idle periods and limited CPU and RAM. CPU and memory use grow with the source PDF and output ZIP, so the app caps conversion at 25 MB and 300 pages. A production service processing untrusted uploads would need authentication, request limits before parsing, isolated workers, and monitoring.

Vercel Functions cap request and response bodies at 4.5 MB, below the 25 MB PDF limit. Direct uploads to object storage would add a service, temporary file management, and cleanup. A single Python web service handles the chosen request size and lets the browser download the ZIP directly.

## Quality and failure handling

- Reject malformed, password-protected, oversized, and nearly textless PDFs early.
- Strip only short repeated page-edge text and isolated page numbers; preserve remaining text as paragraphs. Detect simple chapter headings and create an EPUB navigation table.
- Report pages containing images. Extraction does not preserve image/table layout. A publisher should use the original PDF or Kindle Create for layout-critical work and validate in Kindle Previewer.
- Generate a separate cover and carry exact title/author into EPUB metadata and the submission card. The human checks that the KDP fields match.
- Do not automatically invent the price, rights territories, categories, or AI disclosure. These belong to the rights holder.
- The app has no manuscript store. The web stack may temporarily spool multipart data to disk, and the host receives any PDF sent to a public deployment. The timer stores timestamps and confirmation in browser session storage.

## Verification performed

`python smoke_test.py` verifies text extraction, cover creation, EPUB ZIP integrity, and EPUB XML. The local browser demo uses the three-page sample and downloads the real submission bundle. The three chapter headings and representative text survive conversion. The demo ends at the KDP handoff. The assessor completes the live submission with their own account and manuscript and can verify **In Review** on their Bookshelf.

## References

- [KDP supported manuscript formats](https://kdp.amazon.com/en_US/help/topic/G200634390): EPUB and PDF are supported; PDF language restrictions apply.
- [KDP paths to getting content on Kindle](https://kdp.amazon.com/en_US/help/topic/G79CTKR8BX79E96L): PDF conversion caveats, reflowable benefits, Kindle Previewer.
- [KDP cover image guidelines](https://kdp.amazon.com/en_US/help/topic/G6GTK3T3NUHKLEFX): recommended 1,600 × 2,560 cover.
- [KDP title setup and submission](https://kdp.amazon.com/en_US/help/topic/G73MVSZ5P69VVCN6): Details, Content, Rights & Pricing, Publish button.
- [KDP status definitions](https://kdp.amazon.com/en_US/help/topic/G200627450): In Review versus Live.
- [KDP AI content guidelines](https://kdp.amazon.com/en_US/help/topic/G200672390): disclose AI-generated content; AI-assisted editing does not require disclosure.
- [Render free service documentation](https://render.com/docs/free): free service idle spin-down.
- [Vercel Functions limits](https://vercel.com/docs/functions/limitations): standard 4.5 MB payload limit.
