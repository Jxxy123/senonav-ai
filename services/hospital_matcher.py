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

CAPABILITY_WEIGHTS = {
    "breast surgery": 1.25,
    "medical oncology": 1.25,
    "radiation oncology": 1.0,
    "pathology review": 1.2,
    "breast imaging": 1.1,
    "multidisciplinary tumour board": 1.2,
    "genetic counselling": 0.7,
    "international patient support": 0.8,
    "palliative care": 0.6,
}


def _normalise(value: str) -> str:
    text = value.strip().lower()
    return ALIASES.get(text, text)


def load_hospitals() -> list[dict]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def match_hospitals(requirements: list[str], preferred_country: str | None = None) -> list[dict]:
    wanted = {_normalise(item) for item in requirements if item}
    total_weight = sum(CAPABILITY_WEIGHTS.get(item, 1.0) for item in wanted) or 1.0
    results: list[dict] = []

    for hospital in load_hospitals():
        available = {_normalise(item) for item in hospital["capabilities"]}
        matched = sorted(wanted & available)
        missing = sorted(wanted - available)
        matched_weight = sum(CAPABILITY_WEIGHTS.get(item, 1.0) for item in matched)
        score = round(100 * matched_weight / total_weight)
        destination_match = bool(
            preferred_country and hospital["country"].lower() == preferred_country.lower()
        )
        explanation = (
            f"{len(matched)} of {len(wanted)} requested service capabilities are listed in the curated record. "
            "The score reflects service coverage only—not outcomes, cost, quality, or clinical suitability."
        )
        results.append(
            {
                **hospital,
                "match_score": score,
                "matched": matched,
                "missing": missing,
                "destination_match": destination_match,
                "explanation": explanation,
            }
        )

    return sorted(
        results,
        key=lambda item: (item["match_score"], item["destination_match"], item["last_verified"]),
        reverse=True,
    )
