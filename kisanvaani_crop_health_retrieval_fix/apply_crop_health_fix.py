from pathlib import Path

ROOT = Path.cwd()
RETRIEVAL = ROOT / "backend" / "app" / "agents" / "retrieval.py"
TESTS = ROOT / "tests" / "test_api.py"

if not RETRIEVAL.is_file() or not TESTS.is_file():
    raise SystemExit("Run this script from the KisanVaani repository root. Expected backend/app/agents/retrieval.py and tests/test_api.py.")

retrieval = RETRIEVAL.read_text(encoding="utf-8")
tests = TESTS.read_text(encoding="utf-8")

helper_anchor = "def _tokens(text: str) -> list[str]:"
helper = r'''
def _mentioned_crop_name(question: str) -> str | None:
    # Extract a crop explicitly named in common farmer phrasing.
    q = str(question or "").casefold()
    patterns = (
        r"\b(?:my|the)\s+([a-z][a-z-]{2,})\s+(?:plant|crop|field)\b",
        r"\bon\s+(?:my\s+)?([a-z][a-z-]{2,})\s+(?:plant|crop|leaves|leaf)\b",
    )
    non_crop_words = {
        "plant", "crop", "field", "leaves", "leaf", "white", "yellow",
        "brown", "black", "green", "small", "healthy", "sick",
    }
    for pattern in patterns:
        match = re.search(pattern, q)
        if match:
            candidate = match.group(1)
            if candidate not in non_crop_words:
                return candidate
    return None


'''
if "def _mentioned_crop_name(" not in retrieval:
    if helper_anchor not in retrieval:
        raise SystemExit("Could not find token helper insertion point. No files changed.")
    retrieval = retrieval.replace(helper_anchor, helper + helper_anchor, 1)

anchor = '    is_crop_health_question = bool(question_tokens.intersection(CROP_HEALTH_TERMS))\n\n    ranked = []'
replacement = '''    is_crop_health_question = bool(
        question_tokens.intersection(CROP_HEALTH_TERMS)
        or any(term in question.casefold() for term in ("plant", "white spot", "white spots"))
    )
    mentioned_crop = _mentioned_crop_name(question) if is_crop_health_question else None

    ranked = []'''
if anchor in retrieval:
    retrieval = retrieval.replace(anchor, replacement, 1)
elif "mentioned_crop = _mentioned_crop_name(question)" not in retrieval:
    raise SystemExit("Could not find the crop-health ranking insertion point. No files changed.")

guard_anchor = '        meta = doc["metadata"]\n        searchable_tokens = set(_tokens('
guard_replacement = '''        meta = doc["metadata"]

        if is_crop_health_question:
            domains = {
                part.strip().casefold()
                for part in str(meta.get("domain", "")).split("|")
            }
            if "crop_health" not in domains:
                continue
            if mentioned_crop and str(meta.get("crop", "")).casefold() != mentioned_crop:
                continue

        searchable_tokens = set(_tokens('''
if guard_anchor in retrieval and 'if mentioned_crop and str(meta.get("crop"' not in retrieval:
    retrieval = retrieval.replace(guard_anchor, guard_replacement, 1)
elif guard_anchor not in retrieval:
    raise SystemExit("Could not find document-ranking guard insertion point. No files changed.")

test_name = "test_chrysanthemum_white_spots_escalates_without_matching_crop_guide"
if test_name not in tests:
    tests += '''

# Safety regression: never answer a crop-health question from an unrelated guide.
def test_chrysanthemum_white_spots_escalates_without_matching_crop_guide():
    response = client.post(
        "/ask",
        json={
            "question": "I am seeing white spots on my chrysanthemum plant what can be the reason and how can I fix it",
            "farmer_id": "F0001",
            "language": "en",
        },
        headers={"X-User-Id": "F0001", "X-User-Role": "farmer"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "escalated"
    assert body.get("sources", []) == []
    assert "expert" in body["answer"].casefold() or "guide" in body["answer"].casefold()


def test_crop_health_retrieval_never_returns_finance_or_scheme_documents():
    from backend.app.agents.retrieval import search_knowledge

    result = search_knowledge(
        "white spots on my chrysanthemum plant",
        language="en",
        state="Madhya Pradesh",
    )
    assert all(
        "crop_health" in {
            part.strip().casefold()
            for part in item["citation"].get("domain", "").split("|")
        }
        for item in result["results"]
    )
    assert all(
        item["citation"].get("crop", "").casefold() == "chrysanthemum"
        for item in result["results"]
    )
'''
RETRIEVAL.write_text(retrieval, encoding="utf-8")
TESTS.write_text(tests, encoding="utf-8")

print("Applied crop-health retrieval guard and added 2 regression tests.")
print("Run: python -m pytest -q")
