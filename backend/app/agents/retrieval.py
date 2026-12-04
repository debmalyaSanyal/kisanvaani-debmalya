from __future__ import annotations

from collections import Counter
from datetime import date
from pathlib import Path
import csv
import math
import re

from backend.app.services.data import DATA

# The assignment requires all time-sensitive document decisions to use this clock.
EVALUATION_DATE = date(2026, 12, 1)
MANIFEST_PATH = DATA / "knowledge" / "manifest.csv"
TOKEN_RE = re.compile(r"[^\W_]+", flags=re.UNICODE)

# Remove question scaffolding that otherwise gives unrelated documents a score.
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "can", "do", "does", "for",
    "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "the",
    "to", "was", "we", "what", "when", "where", "which", "who", "why",
    "with", "would", "you", "your", "please", "tell", "about",
}

# If a question names a crop, never return a document that does not mention it.
# This is intentionally conservative: missing evidence should trigger escalation.
CROP_TERMS = {
    "arecanut", "banana", "cotton", "groundnut", "maize", "mustard",
    "onion", "paddy", "rice", "soybean", "sugarcane", "tomato",
    "turmeric", "wheat", "chilli", "chili", "grapes", "mango",
}
CROP_HEALTH_TERMS = {
    "disease", "diseases", "pest", "pests", "leaf", "leaves", "symptom",
    "symptoms", "treatment", "treatments", "cure", "infection", "fungus",
    "fungal", "blight", "wilt", "rot", "spots", "yellowing",
}


def _tokens(text: str) -> list[str]:
    return [
        t.casefold()
        for t in TOKEN_RE.findall(str(text or ""))
        if len(t) > 1 and t.casefold() not in STOPWORDS
    ]


def _read_manifest() -> list[dict]:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Knowledge manifest not found: {MANIFEST_PATH}")
    with MANIFEST_PATH.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def active_documents() -> list[dict]:
    """Return documents effective at the fixed evaluation date, excluding superseded versions."""
    rows = _read_manifest()
    active = []
    for row in rows:
        effective = date.fromisoformat(row["effective_from"])
        if effective > EVALUATION_DATE:
            continue
        if str(row.get("superseded_by", "")).strip():
            continue
        row["version"] = int(row.get("version") or 1)
        active.append(row)
    return active


def _extract_markdown(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    # Front matter is metadata duplicated in the manifest; keep only the body.
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4:]
    return text


def _extract_docx(path: Path) -> str:
    from docx import Document
    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n".join(parts)


def _extract_pdf(path: Path) -> tuple[str, list[int], bool]:
    """Extract text page-by-page. OCR is attempted only when pytesseract is installed."""
    import fitz

    pdf = fitz.open(str(path))
    page_texts: list[str] = []
    ocr_used = False
    for page in pdf:
        text = page.get_text("text").strip()
        if len(text) < 30:
            try:
                import pytesseract
                from PIL import Image
                import io
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.open(io.BytesIO(pix.tobytes("png")))
                text = pytesseract.image_to_string(image).strip()
                ocr_used = bool(text) or ocr_used
            except Exception:
                # A scanned document without a working OCR engine is not indexed as evidence.
                text = ""
        page_texts.append(text)
    pdf.close()
    return "\n".join(t for t in page_texts if t), list(range(1, len(page_texts) + 1)), ocr_used


def _extract_document(row: dict) -> tuple[str, bool]:
    path = DATA / row["path"]
    if not path.exists():
        return "", False
    suffix = path.suffix.casefold()
    if suffix in {".md", ".markdown"}:
        return _extract_markdown(path), False
    if suffix == ".docx":
        return _extract_docx(path), False
    if suffix == ".pdf":
        content, _, ocr_used = _extract_pdf(path)
        return content, ocr_used
    return "", False


def _glossary_expansions(query: str) -> list[str]:
    """Expand known local-language terms using the supplied glossary only."""
    path = DATA / "structured" / "glossary.csv"
    if not path.exists():
        return []
    q = query.casefold()
    expansions: list[str] = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            variants = [row.get("term", ""), row.get("romanised", "")]
            if any(v and v.casefold() in q for v in variants):
                expansions.extend([row.get("english", ""), row.get("term", ""), row.get("romanised", "")])
    return expansions


def _chunk_text(text: str, size: int = 900, overlap: int = 140) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    chunks = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + size)
        if end < len(clean):
            boundary = clean.rfind(". ", start, end)
            if boundary > start + size // 2:
                end = boundary + 1
        chunk = clean[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(clean):
            break
        start = max(start + 1, end - overlap)
    return chunks


def _bm25_score(query_tokens: list[str], docs_tokens: list[list[str]], index: int) -> float:
    if not query_tokens:
        return 0.0
    n_docs = len(docs_tokens)
    avgdl = sum(len(d) for d in docs_tokens) / max(1, n_docs)
    frequencies = Counter()
    for tokens in docs_tokens:
        frequencies.update(set(tokens))
    doc_tokens = docs_tokens[index]
    tf = Counter(doc_tokens)
    k1, b = 1.5, 0.75
    score = 0.0
    for term in set(query_tokens):
        freq = tf.get(term, 0)
        if not freq:
            continue
        df = frequencies[term]
        idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
        denom = freq + k1 * (1 - b + b * len(doc_tokens) / max(1.0, avgdl))
        score += idf * (freq * (k1 + 1)) / denom
    return score


def search_knowledge(
    question: str,
    *,
    language: str = "en",
    state: str | None = None,
    crop: str | None = None,
    top_k: int = 3,
) -> dict:
    """Small, auditable BM25 retrieval MVP with manifest filters and source metadata."""
    docs = []
    warnings = []
    for row in active_documents():
        if state and row.get("state", "ALL") not in {"", "ALL", state}:
            continue
        if crop and row.get("crop") and row["crop"].casefold() != crop.casefold():
            continue
        try:
            content, ocr_used = _extract_document(row)
        except Exception as exc:
            warnings.append(f"{row.get('doc_id')}: extraction failed ({type(exc).__name__})")
            continue
        if not content.strip():
            warnings.append(f"{row.get('doc_id')}: no extractable text; OCR may be required")
            continue
        chunks = _chunk_text(content)
        for chunk_no, chunk in enumerate(chunks, start=1):
            metadata = {
                "doc_id": row["doc_id"],
                "title": row["title"],
                "path": row["path"],
                "language": row["language"],
                "domain": row["domain"],
                "state": row["state"],
                "crop": row.get("crop", ""),
                "version": row["version"],
                "effective_from": row["effective_from"],
                "publisher": row["publisher"],
                "chunk": chunk_no,
                "ocr_used": ocr_used,
            }
            docs.append({"text": chunk, "metadata": metadata})

    if not docs:
        return {"results": [], "warnings": warnings, "retrieval": "bm25+glossary"}

    expanded_query = " ".join([question, *_glossary_expansions(question)])
    q_tokens = _tokens(expanded_query)
    docs_tokens = [
        _tokens(d["text"] + " " + d["metadata"]["title"] + " " + d["metadata"]["domain"])
        for d in docs
    ]

    # A crop explicitly named by the farmer is a hard evidence constraint.
    # For example, a turmeric question must not be answered from an insurance
    # document that happens to share generic words such as "crop" or "loss".
    question_tokens = set(_tokens(question))
    named_crops = question_tokens.intersection(CROP_TERMS)
    is_crop_health_question = bool(question_tokens.intersection(CROP_HEALTH_TERMS))

    ranked = []
    for i, doc in enumerate(docs):
        meta = doc["metadata"]
        searchable_tokens = set(_tokens(
            doc["text"] + " " + meta.get("title", "") + " "
            + meta.get("domain", "") + " " + meta.get("crop", "")
        ))

        if (
            named_crops
            and is_crop_health_question
            and not named_crops.intersection(searchable_tokens)
        ):
            continue

        lexical_score = _bm25_score(q_tokens, docs_tokens, i)

        # Do not let the language preference boost turn an unrelated document
        # into a match. A document must first earn a lexical relevance score.
        if lexical_score < 0.25:
            continue

        score = lexical_score
        if crop and meta.get("crop", "").casefold() == crop.casefold():
            score += 0.8
        if language and meta.get("language", "").casefold() == language.casefold():
            score += 0.15
        ranked.append((score, doc))
    ranked.sort(key=lambda item: item[0], reverse=True)

    results = []
    for score, doc in ranked[:max(1, min(top_k, 5))]:
        results.append({
            "score": round(score, 4),
            "excerpt": doc["text"][:650],
            "citation": doc["metadata"],
        })
    return {
        "results": results,
        "warnings": warnings,
        "retrieval": "bm25+glossary",
        "query_language": language,
        "synthetic_data": True,
    }
