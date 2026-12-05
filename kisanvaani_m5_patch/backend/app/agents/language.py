from __future__ import annotations

import csv
import re
from functools import lru_cache

from backend.app.services.data import DATA

SUPPORTED_LANGUAGES = {"en", "hi", "mr", "te", "ta"}
LANGUAGE_NAMES = {"en": "English", "hi": "Hindi", "mr": "Marathi", "te": "Telugu", "ta": "Tamil"}
SCRIPT_PATTERNS = {
    "hi": re.compile(r"[\u0900-\u097F]"),
    "te": re.compile(r"[\u0C00-\u0C7F]"),
    "ta": re.compile(r"[\u0B80-\u0BFF]"),
}


@lru_cache(maxsize=1)
def _glossary_rows() -> tuple[dict[str, str], ...]:
    path = DATA / "structured" / "glossary.csv"
    if not path.exists():
        return ()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return tuple(dict(row) for row in csv.DictReader(handle))


def _normalise_hint(language_hint: str | None) -> str | None:
    if not language_hint:
        return None
    value = language_hint.strip().casefold().replace("_", "-").split("-")[0]
    aliases = {"tel": "te", "tam": "ta", "mar": "mr", "hin": "hi", "eng": "en"}
    value = aliases.get(value, value)
    return value if value in SUPPORTED_LANGUAGES else None


def detect_language(text: str, language_hint: str | None = None) -> dict:
    """Detect supported language from script and supplied glossary; no external API calls."""
    value = str(text or "")
    hint = _normalise_hint(language_hint)
    latin = bool(re.search(r"[A-Za-z]", value))
    script_hits = {code: len(pattern.findall(value)) for code, pattern in SCRIPT_PATTERNS.items()}
    active_scripts = [code for code, count in script_hits.items() if count]
    code_mixed = bool(latin and active_scripts)

    if active_scripts:
        detected = max(active_scripts, key=lambda code: script_hits[code])
        confidence = "high"
        # Devanagari is shared by Hindi and Marathi; use the caller's language hint.
        if detected == "hi":
            detected = hint if hint in {"hi", "mr"} else "hi"
            confidence = "medium"
        return {
            "language": detected,
            "language_name": LANGUAGE_NAMES[detected],
            "confidence": confidence,
            "code_mixed": code_mixed,
            "script": "mixed" if code_mixed else detected,
            "requested_language": hint,
        }

    folded = value.casefold()
    regional_matches: dict[str, int] = {}
    for row in _glossary_rows():
        romanised = str(row.get("romanised", "")).strip().casefold()
        if romanised and re.search(r"(?<!\w)" + re.escape(romanised) + r"(?!\w)", folded):
            code = str(row.get("language", "")).strip().casefold()
            if code in {"hi", "mr", "te", "ta"}:
                regional_matches[code] = regional_matches.get(code, 0) + 1

    if regional_matches:
        regional = max(regional_matches, key=regional_matches.get)
        english_scaffolding = bool(re.search(
            r"\b(the|is|are|how|what|where|can|please|my|for|price|rate|weather|loan|crop)\b",
            folded,
        ))
        mixed = english_scaffolding
        detected = regional
        if hint in {"hi", "mr", "te", "ta"} and not mixed:
            detected = hint
        return {
            "language": detected,
            "language_name": LANGUAGE_NAMES[detected],
            "confidence": "medium",
            "code_mixed": mixed,
            "script": "latin",
            "requested_language": hint,
        }

    detected = "en" if latin or not active_scripts else active_scripts[0]
    if hint and detected == "en" and not latin:
        detected = hint
    return {
        "language": detected,
        "language_name": LANGUAGE_NAMES[detected],
        "confidence": "low" if not latin else "medium",
        "code_mixed": False,
        "script": "latin" if latin else "unknown",
        "requested_language": hint,
    }


def expand_query(question: str) -> str:
    """Add glossary-backed equivalents in every supplied language for cross-language retrieval."""
    folded = str(question or "").casefold()
    expansions: list[str] = []
    for row in _glossary_rows():
        variants = [
            str(row.get("term", "")).strip(),
            str(row.get("romanised", "")).strip(),
            str(row.get("english", "")).strip(),
        ]
        if any(
            variant and re.search(r"(?<!\w)" + re.escape(variant.casefold()) + r"(?!\w)", folded)
            for variant in variants
        ):
            expansions.extend(variants)
    return " ".join([str(question), *expansions])


def supported_languages() -> list[dict[str, str]]:
    return [{"code": code, "name": LANGUAGE_NAMES[code]} for code in ("en", "hi", "mr", "te", "ta")]
