# Design and cost rationale

## Goal and definition of done

Start with a PDF and reach **submitted for publication** in Kindle Direct Publishing (KDP) within 120 minutes. Amazon's later review is outside the clock. The prototype automates the book preparation and gives a guided KDP handoff; a publisher with a configured KDP account completes and confirms the submission. The app cannot truthfully claim a book has been published merely because it produced an EPUB.

## Flow

| Stage | Output | Estimated elapsed time |
| --- | --- | ---: |
| Enter details, upload, extract text, build cover and EPUB | ZIP bundle and warnings | 0–10 min |
| Compare with source in Kindle Previewer or Online Previewer; fix serious issues | Approved manuscript and cover | 10–35 min |
| Complete KDP details, rights, content, AI disclosure, territories, price, and submit | KDP **In Review** status | 35–75 min |
| Buffer for corrections or slow upload | Target before 120 min | 45 min |

These are planning estimates, not a guarantee. A scanned, illustrated, or badly structured PDF can take longer and is outside the prototype's supported fast path. An unconfigured KDP account may require extra setup.

## Why this stack

| Choice | Reason and cost |
| --- | --- |
| FastAPI + a plain HTML page | One small Python service, no JavaScript build, database, queue, or separate frontend host. |
| PyMuPDF | Fast local text extraction with a page-by-page quality check. No per-page OCR or LLM charge for normal PDFs. |
| EPUB 3 ZIP assembled with the standard library | Reflowable text, navigation, and metadata in a KDP-supported format without a conversion SaaS. |
| Pillow cover | Local 1600 × 2560 JPEG in the recommended aspect ratio; no image generation API charge. |
| Render Blueprint | Simple Python deployment with an HTTP endpoint and a suitable request size for a 25 MB PDF. The free tier sleeps when idle; a paid always-on instance is an optional reliability upgrade. |
| Human KDP submission | The publisher owns account access and must confirm rights, disclosures, preview, and pricing. Avoids collecting Amazon credentials or brittle page automation. |

At prototype scale, there is no LLM, OCR, database, object storage, or paid API usage. KDP itself is free to use for self-publishing; hosting can start on Render's free web service, subject to its current limits and cold starts. CPU and RAM grow with the PDF and generated ZIP, so the app caps input at 25 MB and 300 pages. For production, add authentication, rate limits, isolation/virus checks, explicit retention policy, observability, and a queue for larger files.

Vercel is less suitable for this particular implementation because its standard Functions request and response body limit is 4.5 MB, below the chosen PDF cap. A Vercel frontend with direct object-storage uploads could work, but adds services and cost/complexity without improving this prototype.

## Quality and failure handling

- Reject malformed, password-protected, oversized, and nearly textless PDFs early.
- Strip only short repeated page-edge text and isolated page numbers; preserve remaining text as paragraphs. Detect simple chapter headings and create an EPUB navigation table.
- Report pages containing images. Extraction does not preserve image/table layout. A publisher should use the original PDF or Kindle Create for layout-critical work and validate in Kindle Previewer.
- Generate a separate cover and carry exact title/author into EPUB metadata and the submission card. The human checks that the KDP fields match.
- Do not automatically invent the price, rights territories, categories, or AI disclosure. These belong to the rights holder.
- No manuscript is persisted by application code. Reverse proxies and hosting logs should be configured separately for privacy.

## Verification performed

`python smoke_test.py` generates a three-page PDF, extracts its text, builds the cover and EPUB, checks the ZIP structure and parses EPUB XML. This verifies the conversion primitives, not a live KDP upload or Amazon approval. The live demonstration should use a rights-cleared sample and show the KDP Bookshelf **In Review** status after the publisher submits it.

## Source references (checked 17 December 2026)

- [KDP supported manuscript formats](https://kdp.amazon.com/en_US/help/topic/G200634390): EPUB and PDF are supported; PDF language restrictions apply.
- [KDP paths to getting content on Kindle](https://kdp.amazon.com/en_US/help/topic/G79CTKR8BX79E96L): PDF conversion caveats, reflowable benefits, Kindle Previewer.
- [KDP cover image guidelines](https://kdp.amazon.com/en_US/help/topic/G6GTK3T3NUHKLEFX): recommended 1,600 × 2,560 cover.
- [KDP title setup and submission](https://kdp.amazon.com/en_US/help/topic/G73MVSZ5P69VVCN6): Details, Content, Rights & Pricing, Publish button.
- [KDP status definitions](https://kdp.amazon.com/en_US/help/topic/G200627450): In Review versus Live.
- [KDP AI content guidelines](https://kdp.amazon.com/en_US/help/topic/G200672390): disclose AI-generated content; AI-assisted editing does not require disclosure.
- [Render free service documentation](https://render.com/docs/free): free service idle spin-down.
- [Vercel Functions limits](https://vercel.com/docs/functions/limitations): standard 4.5 MB payload limit.
