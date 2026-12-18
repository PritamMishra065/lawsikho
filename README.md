# Kindle Ready

A small web app that turns a text-based PDF into a Kindle submission bundle: `book.epub`, `cover.jpg`, `submission-card.txt`, and `conversion-report.json`. It includes a 120-minute browser timer and a direct link to KDP. The publisher signs in, reviews the preview, supplies the final rights/pricing information, and clicks Publish on KDP. Amazon review follows submission.

## Run locally

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. From a second PowerShell terminal, run `.\.venv\Scripts\python.exe smoke_test.py` for a generated-PDF check.

## Try the assessment demo

Click **Load sample manuscript** to fill in a fictional three-chapter PDF and its metadata. Check the rights box for the sample, then click **Create submission bundle**. The ZIP contains a chaptered EPUB, a JPEG cover, the submission card, and the conversion report. The sample is for testing the conversion. Use your own finished manuscript for a live KDP submission.

## Deploy on Render

1. In the [Render Dashboard](https://dashboard.render.com/), choose **New → Blueprint** and connect the GitHub repository containing this project.
2. Select the branch containing `render.yaml`, leave the Blueprint Path set to `render.yaml`, and click **Deploy Blueprint**. The Blueprint creates a free Python web service. Render uses Python 3.12 from `.python-version` and runs the conversion smoke test during the build.
3. After deployment, open the service's `onrender.com` URL. Visit `/health` and confirm it returns `{"ok":true}`, then upload a short text PDF and check that the ZIP contains all four files.

For a live assessment, open the app before the 120-minute clock starts; Render's free instances may need to wake after being idle. Keep source manuscripts private or deploy to a controlled account. No database, external API key, or KDP credentials are required.

## Submission workflow

1. Upload a text PDF and supply exact title, author, description, keywords, and language. Confirm rights and choose the correct AI content category.
2. Unzip the downloaded bundle. Inspect the conversion report and compare `book.epub` with the source PDF in Kindle Previewer or KDP's online preview.
3. Sign in to [KDP](https://kdp.amazon.com/), create a Kindle eBook, complete book details, upload `book.epub` and `cover.jpg`, preview, fill out all required fields, and submit. The submission card lists the details and steps.
4. Once the KDP Bookshelf shows **In Review**, return to the app and click **Record KDP submission** to stop the timer and show the recorded time. Capture the app timer and KDP Bookshelf status as evidence. Amazon shows **Live** after the book is available for purchase.

### Boundaries

- This prototype supports text-heavy PDFs up to 25 MB and 300 pages. It rejects image-only scans and encrypted PDFs. Run OCR or prepare those in Kindle Create first.
- PDF images, complex tables, equations, columns, footnotes, links, and exact typography may be lost or reordered in the reflowable EPUB. The conversion report warns when pages contain images. Do not submit without previewing.
- The generated cover is a simple starting point. Check its text and suitability before publishing.
- The app processes PDFs for each request and has no manuscript storage. Large multipart uploads can use temporary server files. A public deployment transmits the PDF to its host. The timer and publisher confirmation are local to the browser tab.
- This app does not claim automatic KDP publication. No public KDP publishing API is integrated, and the publisher must make account, rights, disclosure, and price decisions on KDP.

See [DESIGN.md](DESIGN.md) for the architecture, time budget, costs, and tradeoffs.
