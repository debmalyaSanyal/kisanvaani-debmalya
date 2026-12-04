# Milestone 5 — multilingual query understanding

## Delivered
- Deterministic language detection for English, Hindi, Marathi, Telugu and Tamil.
- Devanagari handling uses the caller's Hindi/Marathi language hint because both languages share the script.
- Romanised regional terms are recognised only when present in the supplied cooperative glossary.
- Code-mixed input is flagged when regional script and Latin text appear together, or when glossary-backed Romanised terms occur with common English scaffolding.
- Retrieval expands glossary terms bidirectionally: English terms can match regional-script documents, and regional terms can match English documents.
- Knowledge responses report detected input language, source-document language and whether a translation is still required.

## Safety and limitations
- This is deterministic language identification and glossary expansion, not a machine-translation model.
- The API does not claim to translate source excerpts. If the best source is in another language, translation_required is true so a later response layer can translate it with appropriate safeguards.
- Devanagari alone cannot reliably distinguish Hindi from Marathi; the request language hint is used.
- Romanised detection is limited to terms present in the supplied glossary.
- Missing or irrelevant evidence still escalates; language matching never overrides retrieval relevance or safety filters.

## Validation
Run `python -m pytest -q`. CI is the final test authority for the pushed commit.
