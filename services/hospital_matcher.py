from __future__ import annotations

import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "hospitals.json"

ALIASES = {
    "breast surgical oncology": "breast surgery",
    "surgical oncology": "breast surgery",
    "medical oncologist": "medical oncology",
    "radiation oncologist": "radiation oncology",
    "histopathology": "pathology review",
    "pathology": "pathology review",
    "tumor board": "multidisciplinary tumour board",
    "tumour board": "multidisciplinary tumour board",
    "international desk": "international patient support",
}


def _normalise(value: str) -> str:
    text = value.strip().lower()
    return ALIASES.get(text, text)


def load_hospitals() -> list[dict]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def match_hospitals(requirements: list[str], preferred_country: str | None = None) -> list[dict]:
    wanted = {_normalise(item) for item in requirements if item}
    results = []
    for hospital in load_hospitals():
        available = {_normalise(item) for item in hospital["capabilities"]}
        matched = sorted(wanted & available)
        missing = sorted(wanted - available)
        denominator = max(len(wanted), 1)
        score = round(100 * len(matched) / denominator)
        country_bonus = 5 if preferred_country and hospital["country"].lower() == preferred_country.lower() else 0
        results.append({**hospital, "match_score": min(score + country_bonus, 100), "matched": matched, "missing": missing})
    return sorted(results, key=lambda item: item["match_score"], reverse=True)
