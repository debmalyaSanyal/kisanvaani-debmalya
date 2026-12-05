from pathlib import Path

ROOT = Path.cwd()


def replace_once(path: str, old: str, new: str) -> None:
    file_path = ROOT / path
    content = file_path.read_text(encoding="utf-8")
    if old not in content:
        raise SystemExit(f"Expected code block not found in {path}; no files after this point were changed.")
    file_path.write_text(content.replace(old, new, 1), encoding="utf-8")


# Add the new language module.
source = Path(__file__).parent / "backend/app/agents/language.py"
target = ROOT / "backend/app/agents/language.py"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")

replace_once(
    "backend/app/main.py",
    "from backend.app.agents.retrieval import search_knowledge",
    "from backend.app.agents.retrieval import search_knowledge\nfrom backend.app.agents.language import detect_language",
)
replace_once(
    "backend/app/main.py",
    '''    context = _authorised_farmer_context(payload.farmer_id, x_user_id, x_user_role)\n    result = search_knowledge(\n        payload.question,\n        language=payload.language,\n        state=context["state"],\n        crop=payload.crop,\n    )''',
    '''    context = _authorised_farmer_context(payload.farmer_id, x_user_id, x_user_role)\n    language_info = detect_language(payload.question, payload.language)\n    result = search_knowledge(\n        payload.question,\n        language=language_info["language"],\n        state=context["state"],\n        crop=payload.crop,\n    )''',
)
replace_once(
    "backend/app/main.py",
    '''            "retrieval": result.get("retrieval"),\n            "synthetic_data_notice": "Knowledge-pack documents are synthetic training material, not official agricultural, legal or financial advice.",''',
    '''            "retrieval": result.get("retrieval"),\n            "language": language_info,\n            "synthetic_data_notice": "Knowledge-pack documents are synthetic training material, not official agricultural, legal or financial advice.",''',
)
replace_once(
    "backend/app/main.py",
    '''        "retrieval": result["retrieval"],\n        "warnings": result.get("warnings", []),\n        "synthetic_data_notice": "Knowledge-pack documents are synthetic training material, not official agricultural, legal or financial advice.",''',
    '''        "retrieval": result["retrieval"],\n        "language": language_info,\n        "source_language": citation["language"],\n        "translation_required": citation["language"] != language_info["language"],\n        "warnings": result.get("warnings", []),\n        "synthetic_data_notice": "Knowledge-pack documents are synthetic training material, not official agricultural, legal or financial advice.",''',
)

replace_once(
    "backend/app/agents/retrieval.py",
    "from backend.app.services.data import DATA",
    "from backend.app.services.data import DATA\nfrom backend.app.agents.language import detect_language, expand_query",
)
retrieval_path = ROOT / "backend/app/agents/retrieval.py"
retrieval = retrieval_path.read_text(encoding="utf-8")
start = retrieval.find("def _glossary_expansions(")
end = retrieval.find("\n\ndef _chunk_text", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate glossary helper in retrieval.py")
retrieval = retrieval[:start] + retrieval[end + 2:]
old = '''    expanded_query = " ".join([question, *_glossary_expansions(question)])\n    q_tokens = _tokens(expanded_query)'''
new = '''    language_info = detect_language(question, language)\n    language = language_info["language"]\n    expanded_query = expand_query(question)\n    q_tokens = _tokens(expanded_query)'''
if old not in retrieval:
    raise SystemExit("Could not locate query expansion block in retrieval.py")
retrieval = retrieval.replace(old, new, 1)
old = '''        "query_language": language,\n        "synthetic_data": True,'''
new = '''        "query_language": language,\n        "language_detection": language_info,\n        "synthetic_data": True,'''
if old not in retrieval:
    raise SystemExit("Could not locate retrieval metadata block in retrieval.py")
retrieval_path.write_text(retrieval.replace(old, new, 1), encoding="utf-8")

replace_once(
    "tests/test_api.py",
    "from backend.app.agents.retrieval import active_documents, search_knowledge",
    "from backend.app.agents.retrieval import active_documents, search_knowledge\nfrom backend.app.agents.language import detect_language, expand_query",
)
tests_path = ROOT / "tests/test_api.py"
tests = tests_path.read_text(encoding="utf-8")
if "test_detects_hindi_and_marathi_using_script_and_hint" not in tests:
    tests += '''\n\ndef test_detects_hindi_and_marathi_using_script_and_hint():\n    hindi = detect_language("मंडी भाव क्या है?", "hi")\n    marathi = detect_language("कांदा चाळ कुठे आहे?", "mr")\n    assert hindi["language"] == "hi"\n    assert marathi["language"] == "mr"\n    assert hindi["confidence"] == "medium"\n\n\ndef test_detects_telugu_and_tamil_scripts():\n    telugu = detect_language("పత్తి ధర ఎంత?")\n    tamil = detect_language("நெல் விலை என்ன?")\n    assert telugu["language"] == "te"\n    assert tamil["language"] == "ta"\n\n\ndef test_detects_code_mixed_hindi_english():\n    result = detect_language("What is mandi bhav आज?")\n    assert result["language"] == "hi"\n    assert result["code_mixed"] is True\n\n\ndef test_glossary_expansion_bridges_english_and_regional_crop_terms():\n    expanded = expand_query("Where can I sell paddy?")\n    assert "நெல்" in expanded\n    assert "వడ్లు" in expanded\n\n\ndef test_knowledge_endpoint_reports_language_and_source_language():\n    response = client.post(\n        "/knowledge/ask",\n        headers={"X-User-Id": "F0001", "X-User-Role": "farmer"},\n        json={"farmer_id": "F0001", "question": "How is KCC interest calculated?", "language": "en"},\n    )\n    assert response.status_code == 200\n    body = response.json()\n    assert body["language"]["language"] == "en"\n    assert body["source_language"] == "en"\n    assert body["translation_required"] is False\n'''
    tests_path.write_text(tests, encoding="utf-8")

(ROOT / "MILESTONE_5.md").write_text('''# Milestone 5 — multilingual query understanding\n\n## Delivered\n- Deterministic language detection for English, Hindi, Marathi, Telugu and Tamil.\n- Devanagari handling uses the caller's Hindi/Marathi language hint because both languages share the script.\n- Romanised regional terms are recognised only when present in the supplied cooperative glossary.\n- Code-mixed input is flagged when regional script and Latin text appear together, or when glossary-backed Romanised terms occur with common English scaffolding.\n- Retrieval expands glossary terms bidirectionally: English terms can match regional-script documents, and regional terms can match English documents.\n- Knowledge responses report detected input language, source-document language and whether a translation is still required.\n\n## Safety and limitations\n- This is deterministic language identification and glossary expansion, not a machine-translation model.\n- The API does not claim to translate source excerpts. If the best source is in another language, translation_required is true so a later response layer can translate it with appropriate safeguards.\n- Devanagari alone cannot reliably distinguish Hindi from Marathi; the request language hint is used.\n- Romanised detection is limited to terms present in the supplied glossary.\n- Missing or irrelevant evidence still escalates; language matching never overrides retrieval relevance or safety filters.\n\n## Validation\nRun `python -m pytest -q`. CI is the final test authority for the pushed commit.\n''', encoding="utf-8")

print("Milestone 5 patch applied. Run: python -m pytest -q")
