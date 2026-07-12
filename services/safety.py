from __future__ import annotations

from copy import deepcopy

BLOCKED_PHRASES = {
    "you definitely have": "The uploaded document appears to state",
    "you are cancer-free": "The uploaded material does not establish that conclusion",
    "you need chemotherapy": "A qualified oncology team should discuss whether systemic treatment is appropriate",
    "you need surgery": "A qualified breast surgical team should assess whether surgery is appropriate",
    "you should avoid surgery": "Treatment choices require discussion with a qualified clinical team",
    "your survival chance": "Prognosis cannot be estimated by this navigation tool",
    "best hospital": "capability-matched centre",
    "guaranteed": "not guaranteed",
}


def _clean_string(value: str) -> str:
    cleaned = value
    lowered = cleaned.lower()
    for unsafe, replacement in BLOCKED_PHRASES.items():
        if unsafe in lowered:
            start = lowered.find(unsafe)
            end = start + len(unsafe)
            cleaned = cleaned[:start] + replacement + cleaned[end:]
            lowered = cleaned.lower()
    return cleaned


def sanitize(value):
    if isinstance(value, str):
        return _clean_string(value)
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    if isinstance(value, dict):
        return {key: sanitize(item) for key, item in value.items()}
    return value


def apply_safety_layer(analysis: dict) -> dict:
    safe = sanitize(deepcopy(analysis))
    safe["safety_message"] = (
        "SenoNav AI provides educational and referral-navigation support only. "
        "It does not diagnose cancer, prescribe treatment, rank doctors, or replace a qualified clinical team."
    )
    return safe
