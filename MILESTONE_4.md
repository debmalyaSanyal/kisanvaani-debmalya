# Milestone 4 — Knowledge retrieval (RAG foundation)

## Included
- Manifest-driven document discovery.
- Markdown and DOCX text extraction; PDF extraction with PyMuPDF.
- Optional OCR attempt for scanned PDFs through `pytesseract` when the Tesseract binary is installed.
- Fixed evaluation date (`2026-12-01`) and exclusion of superseded documents.
- State and crop metadata filters.
- BM25 lexical retrieval with expansions from the supplied multilingual glossary.
- Extractive answers with document ID, title, version, effective date, publisher, path and chunk citations.
- Authenticated `/knowledge/ask` endpoint that derives farmer state from the authorised farmer record.
- Safe escalation when no extractable/relevant evidence is available.

## Install
Run:

```bash
python -m pip install -r requirements.txt
```

For scanned-PDF OCR on Windows, install the Tesseract OCR application separately and ensure `tesseract.exe` is on PATH. OCR is optional; a scanned document with no extractable text is surfaced as a warning and is not treated as evidence.

## Run
```bash
python -m pytest -q
uvicorn backend.app.main:app --reload
```

POST `/knowledge/ask`:

```json
{
  "farmer_id": "F0001",
  "question": "How is KCC interest calculated?",
  "language": "en"
}
```

Headers:
- `X-User-Id: F0001`
- `X-User-Role: farmer`

## Important limitations
This milestone is an auditable retrieval foundation, not a complete generative multilingual RAG system. It uses BM25 plus only the translations present in the supplied glossary; it does not claim semantic cross-language understanding for every language. It returns an extractive passage rather than an LLM-generated paraphrase. OCR depends on a separately installed Tesseract binary. The next milestone should add multilingual embedding retrieval, OCR validation on the scanned circular, and native-speaker evaluation for Hindi, Marathi, Telugu and Tamil.

All knowledge-pack documents are synthetic training material. Do not treat the content as official farming, legal, insurance or financial advice.
