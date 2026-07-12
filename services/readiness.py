from __future__ import annotations


CHECKLIST = {
    "pathology_diagnosis": ("Pathology diagnosis", 15),
    "laterality": ("Breast side / laterality", 7),
    "histology_and_grade": ("Histology and grade", 11),
    "receptor_profile": ("ER / PR / HER2 profile", 14),
    "her2_resolution": ("HER2 resolution when equivocal", 10),
    "breast_imaging": ("Current breast imaging", 10),
    "axillary_assessment": ("Axillary / lymph-node assessment", 10),
    "clinical_stage": ("Clinical stage", 8),
    "pathology_materials": ("Slides / blocks availability", 5),
    "medication_summary": ("Medication and comorbidity summary", 5),
    "multidisciplinary_review": ("Multidisciplinary review", 5),
}

STATUS_FACTORS = {
    "present": 1.0,
    "unclear": 0.35,
    "missing": 0.0,
    "not applicable": None,
}


def calculate_readiness(analysis: dict) -> dict:
    supplied = {item.get("key"): item for item in analysis.get("readiness_checklist", [])}
    rows: list[dict] = []
    earned = 0.0
    available = 0.0

    for key, (label, weight) in CHECKLIST.items():
        item = supplied.get(key, {})
        status = str(item.get("status", "missing")).lower()
        if status not in STATUS_FACTORS:
            status = "missing"
        factor = STATUS_FACTORS[status]
        if factor is not None:
            available += weight
            earned += weight * factor
        rows.append(
            {
                "key": key,
                "label": label,
                "status": status,
                "weight": weight,
                "evidence": item.get("evidence", "Not assessed in the structured response."),
            }
        )

    score = round(100 * earned / available) if available else 0
    present = sum(1 for row in rows if row["status"] == "present")
    open_items = sum(1 for row in rows if row["status"] in {"missing", "unclear"})
    return {"score": score, "rows": rows, "present": present, "open_items": open_items}
