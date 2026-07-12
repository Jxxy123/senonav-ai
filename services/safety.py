from __future__ import annotations

import re
from copy import deepcopy


BLOCKED_PATTERNS = {
    r"\byou definitely have\b": "The document appears to state",
    r"\byou are cancer[- ]free\b": "The uploaded material does not establish that conclusion",
    r"\byou need chemotherapy\b": "A qualified oncology team should assess whether systemic treatment is appropriate",
    r"\byou need surgery\b": "A qualified breast surgical team should assess whether surgery is appropriate",
    r"\byou should avoid surgery\b": "Treatment choices require discussion with a qualified clinical team",
    r"\byour survival chance\b": "Prognosis cannot be estimated by this navigation tool",
    r"\bbest hospital\b": "capability-matched centre",
    r"\bguaranteed\b": "not guaranteed",
}

ALLOWED_CHECK_KEYS = {
    "pathology_diagnosis",
    "laterality",
    "histology_and_grade",
    "receptor_profile",
    "her2_resolution",
    "breast_imaging",
    "axillary_assessment",
    "clinical_stage",
    "pathology_materials",
    "medication_summary",
    "multidisciplinary_review",
}


def _clean_string(value: str) -> str:
    cleaned = value.strip()
    for pattern, replacement in BLOCKED_PATTERNS.items():
        cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
    return cleaned


def sanitize(value):
    if isinstance(value, str):
        return _clean_string(value)
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    if isinstance(value, dict):
        return {key: sanitize(item) for key, item in value.items()}
    return value


def _dedupe_dicts(items: list[dict], key: str) -> list[dict]:
    seen: set[str] = set()
    output: list[dict] = []
    for item in items:
        token = str(item.get(key, "")).strip().lower()
        if not token or token in seen:
            continue
        seen.add(token)
        output.append(item)
    return output


def _dedupe_strings(items: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for value in items:
        token = value.strip().lower()
        if not token or token in seen:
            continue
        seen.add(token)
        output.append(value.strip())
    return output


def apply_safety_layer(analysis: dict) -> dict:
    safe = sanitize(deepcopy(analysis))
    safe["confirmed_findings"] = _dedupe_dicts(safe.get("confirmed_findings", []), "finding")[:24]
    safe["missing_or_unclear_information"] = _dedupe_dicts(
        safe.get("missing_or_unclear_information", []), "item"
    )[:24]
    safe["recommended_specialists"] = _dedupe_dicts(
        safe.get("recommended_specialists", []), "specialist"
    )[:10]
    safe["questions_for_the_doctor"] = _dedupe_strings(safe.get("questions_for_the_doctor", []))[:14]
    safe["next_steps"] = _dedupe_strings(safe.get("next_steps", []))[:12]
    safe["hospital_requirements"] = _dedupe_strings(safe.get("hospital_requirements", []))[:14]
    safe["red_flags_for_human_review"] = _dedupe_strings(
        safe.get("red_flags_for_human_review", [])
    )[:10]
    safe["confidence_and_limitations"] = _dedupe_strings(
        safe.get("confidence_and_limitations", [])
    )[:10]

    checklist: list[dict] = []
    for item in safe.get("readiness_checklist", []):
        if item.get("key") in ALLOWED_CHECK_KEYS:
            checklist.append(item)
    safe["readiness_checklist"] = _dedupe_dicts(checklist, "key")

    safe["safety_message"] = (
        "SenoNav AI provides document organisation and referral-navigation support only. "
        "It does not diagnose cancer, prescribe treatment, estimate prognosis, or replace a qualified clinical team."
    )
    return safe
