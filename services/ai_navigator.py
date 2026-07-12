from __future__ import annotations

import json
import os
import re
from typing import Any

from openai import OpenAI
from pydantic import ValidationError

from .report_reader import VisionPage
from .safety import apply_safety_layer
from .schemas import AnalysisResult


CHECKLIST_KEYS = [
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
]

SYSTEM_PROMPT = """
You are SenoNav AI's clinical-document navigation engine.

MISSION
Create an evidence-grounded referral-preparation record from breast-cancer-related documents. This is navigation support, not diagnosis or treatment advice.

EVIDENCE DISCIPLINE
1. Use only text visibly present in the supplied documents or page images.
2. Every confirmed finding must include a short exact quote, document name, and page number.
3. Never convert missing information into a negative result.
4. Never invent a clinical stage, treatment plan, prognosis, recurrence risk, or hospital ranking.
5. If a page contains raw diagnostic imagery, do not interpret the image itself. You may transcribe visible report text and labels only.
6. Distinguish direct evidence from limited interpretation.
7. For a core-biopsy-only package, surgical margins are usually not applicable; do not list margins as missing unless surgery/excision is documented.
8. Recommend genetic counselling only when the documents or context provide a reason such as young age, family history, bilateral disease, or an explicit clinical criterion.
9. When HER2 IHC is 2+ or described as equivocal, mark HER2 resolution as unclear/missing until an ISH result is supplied.
10. Use the patient's preferred language for the plain-language summary and questions when feasible; keep medical terms accurate.

READINESS CHECKLIST
Return exactly these keys, each once:
- pathology_diagnosis
- laterality
- histology_and_grade
- receptor_profile
- her2_resolution
- breast_imaging
- axillary_assessment
- clinical_stage
- pathology_materials
- medication_summary
- multidisciplinary_review

For each checklist key use status: present, missing, unclear, or not applicable.

OUTPUT
Return valid JSON only. No markdown and no hidden reasoning.
{
  "plain_language_summary": "string",
  "confirmed_findings": [
    {
      "finding": "string",
      "category": "pathology|biomarker|imaging|clinical|medication|other",
      "source_quote": "short exact quote",
      "document": "filename",
      "page": 1,
      "confidence": "high|medium|low",
      "evidence_type": "direct|interpreted"
    }
  ],
  "missing_or_unclear_information": [
    {
      "item": "string",
      "status": "not found|unclear|conflicting",
      "why_it_matters": "string",
      "next_question": "string"
    }
  ],
  "readiness_checklist": [
    {"key": "one allowed key", "status": "present|missing|unclear|not applicable", "evidence": "short explanation"}
  ],
  "recommended_specialists": [
    {"specialist": "string", "reason": "string", "human_review_required": true}
  ],
  "questions_for_the_doctor": ["string"],
  "next_steps": ["string"],
  "navigation_priority": "routine|prompt human follow-up|urgent human review",
  "hospital_requirements": ["breast surgery", "medical oncology", "radiation oncology", "pathology review", "breast imaging", "multidisciplinary tumour board", "genetic counselling", "international patient support"],
  "red_flags_for_human_review": ["string"],
  "confidence_and_limitations": ["string"]
}
""".strip()


def _client() -> tuple[OpenAI, str, str]:
    base_url = os.getenv("LLM_BASE_URL", "http://127.0.0.1:8000/v1").strip()
    api_key = os.getenv("LLM_API_KEY", "not-needed").strip() or "not-needed"
    model = os.getenv("LLM_MODEL", "Qwen/Qwen2.5-VL-7B-Instruct").strip()
    provider = os.getenv("LLM_PROVIDER", "amd-vllm").strip()
    if not base_url:
        raise RuntimeError("LLM_BASE_URL is missing.")
    return OpenAI(base_url=base_url, api_key=api_key), model, provider


def _extract_json(raw: str) -> dict[str, Any]:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start == -1 or end == -1:
            raise ValueError("The model did not return a JSON object.")
        return json.loads(raw[start : end + 1])


def _quote_for(report_text: str, needle: str) -> str:
    lower = report_text.lower()
    position = lower.find(needle.lower())
    if position < 0:
        return needle
    line_start = report_text.rfind("\n", 0, position) + 1
    line_end = report_text.find("\n", position)
    if line_end < 0:
        line_end = len(report_text)
    return report_text[line_start:line_end].strip()[:450]


def _find_page_and_document(report_text: str, needle: str) -> tuple[str, int]:
    marker_pattern = re.compile(r"--- Document: (.*?) \| Page (\d+) ---")
    lower = report_text.lower()
    position = lower.find(needle.lower())
    if position < 0:
        return "uploaded report", 1
    matches = list(marker_pattern.finditer(report_text[:position]))
    if not matches:
        return "uploaded report", 1
    latest = matches[-1]
    return latest.group(1), int(latest.group(2))


def _present(text: str, terms: list[str]) -> bool:
    lower = text.lower()
    return any(term in lower for term in terms)


def _checklist_item(key: str, status: str, evidence: str) -> dict[str, str]:
    return {"key": key, "status": status, "evidence": evidence}


def _fallback_analysis(report_text: str, vision_pages: list[VisionPage]) -> dict[str, Any]:
    lower = report_text.lower()
    findings: list[dict[str, Any]] = []

    patterns = [
        ("invasive ductal carcinoma", "Pathology states invasive ductal carcinoma.", "pathology"),
        ("invasive carcinoma", "Pathology states invasive carcinoma.", "pathology"),
        ("grade 2", "A grade 2 result is stated.", "pathology"),
        ("grade ii", "A grade II result is stated.", "pathology"),
        ("estrogen receptor", "An estrogen-receptor result is documented.", "biomarker"),
        ("progesterone receptor", "A progesterone-receptor result is documented.", "biomarker"),
        ("her2", "A HER2 result is documented.", "biomarker"),
        ("ki-67", "A Ki-67 result is documented.", "biomarker"),
        ("left breast", "The left breast is identified in the supplied text.", "clinical"),
        ("right breast", "The right breast is identified in the supplied text.", "clinical"),
    ]
    seen: set[str] = set()
    for needle, finding, category in patterns:
        if needle in lower and finding not in seen:
            document, page = _find_page_and_document(report_text, needle)
            findings.append(
                {
                    "finding": finding,
                    "category": category,
                    "source_quote": _quote_for(report_text, needle),
                    "document": document,
                    "page": page,
                    "confidence": "medium",
                    "evidence_type": "direct",
                }
            )
            seen.add(finding)

    her2_equivocal = _present(lower, ["her2 immunohistochemistry: 2+", "her2 2+", "equivocal"])
    has_imaging = _present(lower, ["mammography", "ultrasound", "usg", "breast imaging", "imaging note"])
    has_axillary = _present(lower, ["axillary", "lymph node", "lymph-node"])
    has_stage = bool(re.search(r"\b(stage|tnm)\s*[0-4ivx]+\b", lower))

    readiness = [
        _checklist_item("pathology_diagnosis", "present" if _present(lower, ["carcinoma", "malignancy"]) else "missing", "Pathology diagnosis found." if _present(lower, ["carcinoma", "malignancy"]) else "No pathology diagnosis detected."),
        _checklist_item("laterality", "present" if _present(lower, ["left breast", "right breast"]) else "missing", "Breast side is documented." if _present(lower, ["left breast", "right breast"]) else "Breast side not detected."),
        _checklist_item("histology_and_grade", "present" if _present(lower, ["grade 1", "grade 2", "grade 3", "grade i", "grade ii", "grade iii"]) else "unclear", "Histology/grade wording detected." if _present(lower, ["grade 1", "grade 2", "grade 3", "grade i", "grade ii", "grade iii"]) else "Grade not clearly detected."),
        _checklist_item("receptor_profile", "present" if _present(lower, ["estrogen receptor", "progesterone receptor", "her2"]) else "missing", "Receptor information detected." if _present(lower, ["estrogen receptor", "progesterone receptor", "her2"]) else "No receptor profile detected."),
        _checklist_item("her2_resolution", "unclear" if her2_equivocal else ("present" if "her2" in lower else "not applicable"), "HER2 appears equivocal and requires confirmation." if her2_equivocal else "No unresolved equivocal HER2 wording detected."),
        _checklist_item("breast_imaging", "present" if has_imaging else "missing", "Imaging report wording detected." if has_imaging else "No breast imaging report detected."),
        _checklist_item("axillary_assessment", "present" if has_axillary else "missing", "Axillary/lymph-node assessment wording detected." if has_axillary else "No axillary assessment detected."),
        _checklist_item("clinical_stage", "present" if has_stage else "missing", "Stage wording detected." if has_stage else "No explicit clinical stage detected."),
        _checklist_item("pathology_materials", "present" if _present(lower, ["slides available", "blocks available", "paraffin block"]) else "missing", "Pathology material availability detected." if _present(lower, ["slides available", "blocks available", "paraffin block"]) else "Slide/block availability not detected."),
        _checklist_item("medication_summary", "present" if _present(lower, ["medication list", "current medications"]) else "missing", "Medication summary detected." if _present(lower, ["medication list", "current medications"]) else "Medication summary not detected."),
        _checklist_item("multidisciplinary_review", "present" if _present(lower, ["multidisciplinary", "tumour board", "tumor board"]) else "missing", "Multidisciplinary review detected." if _present(lower, ["multidisciplinary", "tumour board", "tumor board"]) else "Multidisciplinary review not detected."),
    ]

    gaps = []
    for item in readiness:
        if item["status"] in {"missing", "unclear"}:
            label = item["key"].replace("_", " ").title()
            gaps.append(
                {
                    "item": label,
                    "status": "unclear" if item["status"] == "unclear" else "not found",
                    "why_it_matters": "This information can improve referral preparation and help a human care team confirm the next review pathway.",
                    "next_question": f"Is {label.lower()} available, pending, or not yet requested?",
                }
            )

    if vision_pages and not findings:
        summary = (
            "The uploaded package contains scanned pages, but the configured endpoint did not return structured page evidence. "
            "A vision-capable model or readable text PDF is required for document extraction."
        )
    else:
        summary = (
            "The supplied records contain breast-cancer-related information. SenoNav has organised the detected evidence and highlighted open referral items for qualified human review."
        )

    result = {
        "plain_language_summary": summary,
        "confirmed_findings": findings,
        "missing_or_unclear_information": gaps,
        "readiness_checklist": readiness,
        "recommended_specialists": [
            {"specialist": "Breast surgical oncology", "reason": "Review local breast findings and coordinate surgical assessment when clinically appropriate.", "human_review_required": True},
            {"specialist": "Medical oncology", "reason": "Review pathology, biomarkers, staging information, and the broader care pathway.", "human_review_required": True},
            {"specialist": "Breast pathology review", "reason": "Confirm pathology wording, grade, and biomarker documentation.", "human_review_required": True},
        ],
        "questions_for_the_doctor": [
            "Which findings in these documents are confirmed, and which are still pending?",
            "Are original pathology slides, blocks, or imaging files required for the second opinion?",
            "What information is still needed before the multidisciplinary review?",
        ],
        "next_steps": [
            "Collect the complete pathology and breast-imaging records.",
            "Confirm unresolved biomarker, staging, and axillary-assessment information with the treating team.",
            "Prepare original imaging files and pathology materials if the receiving centre requests them.",
        ],
        "navigation_priority": "prompt human follow-up",
        "hospital_requirements": [
            "breast surgery",
            "medical oncology",
            "pathology review",
            "breast imaging",
            "multidisciplinary tumour board",
            "international patient support",
        ],
        "red_flags_for_human_review": [],
        "confidence_and_limitations": [
            "Local safety mode uses conservative term detection and cannot replace a vision-capable clinical-document model.",
            "All outputs require review by qualified clinicians or patient navigators.",
        ],
    }
    return result


def _validate_result(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        return AnalysisResult.model_validate(payload).model_dump()
    except ValidationError as exc:
        raise ValueError(f"Structured response validation failed: {exc}") from exc


def analyze_report(
    report_text: str,
    patient_context: dict[str, str],
    vision_pages: list[VisionPage] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    vision_pages = vision_pages or []
    try:
        client, model, provider = _client()
        prompt = f"""
PATIENT CONTEXT
Country: {patient_context.get('country', 'Not provided')}
Preferred language: {patient_context.get('language', 'English')}
Navigation goal: {patient_context.get('goal', 'Referral preparation')}
Destination preference: {patient_context.get('destination', 'No preference')}

DOCUMENT TEXT WITH PAGE MARKERS
{report_text[:60000]}
""".strip()

        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        for page in vision_pages:
            content.append(
                {
                    "type": "text",
                    "text": (
                        f"The following image is Document: {page.document} | Page {page.page}. "
                        "Transcribe and organise visible report text. Do not interpret raw diagnostic imagery."
                    ),
                }
            )
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": page.data_uri, "detail": "high"},
                }
            )

        response = client.chat.completions.create(
            model=model,
            temperature=0.05,
            max_tokens=4200,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": content},
            ],
        )
        raw = response.choices[0].message.content or ""
        result = apply_safety_layer(_validate_result(_extract_json(raw)))
        meta = {
            "mode": "live",
            "provider": provider,
            "model": model,
            "vision_pages": len(vision_pages),
            "engine_label": "Live clinical-document reasoning",
        }
        return result, meta
    except Exception as exc:
        result = apply_safety_layer(_fallback_analysis(report_text, vision_pages))
        meta = {
            "mode": "fallback",
            "provider": "local safety mode",
            "model": "deterministic evidence rules",
            "vision_pages": len(vision_pages),
            "error": str(exc),
            "engine_label": "Safety review mode",
        }
        return result, meta
