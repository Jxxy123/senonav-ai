from __future__ import annotations

import json
import os
import re
from typing import Any

from openai import OpenAI

from .safety import apply_safety_layer

SYSTEM_PROMPT = """
You are the structured care-navigation engine for SenoNav AI.

PURPOSE
Transform breast-cancer-related documents into a safe, patient-facing referral preparation record.

STRICT SAFETY RULES
- Do not diagnose, stage, prescribe, recommend a treatment, estimate survival, or call a hospital/doctor the best.
- Never infer that a missing test is negative. Write "not found in the uploaded documents".
- Separate direct document evidence from interpretation.
- Every confirmed finding must include a short exact quote and document/page reference from the supplied text markers.
- Specialist and hospital outputs are service categories for human review, not treatment advice.
- If evidence is uncertain or conflicting, say so explicitly.
- Return valid JSON only, with no markdown.

OUTPUT SCHEMA
{
  "plain_language_summary": "string",
  "confirmed_findings": [
    {"finding":"string", "source_quote":"string", "document":"string", "page":1, "confidence":"high|medium|low"}
  ],
  "missing_or_unclear_information": [
    {"item":"string", "status":"not found|unclear|conflicting", "why_it_matters":"string", "next_question":"string"}
  ],
  "recommended_specialists": [
    {"specialist":"string", "reason":"string", "human_review_required":true}
  ],
  "questions_for_the_doctor": ["string"],
  "next_steps": ["string"],
  "navigation_priority": "routine|prompt human follow-up|urgent human review",
  "hospital_requirements": ["breast surgery", "medical oncology", "radiation oncology", "pathology review", "breast imaging", "multidisciplinary tumour board", "genetic counselling", "international patient support"],
  "confidence_and_limitations": ["string"]
}
""".strip()


def _client() -> tuple[OpenAI, str, str]:
    base_url = os.getenv("LLM_BASE_URL", "https://api.fireworks.ai/inference/v1").strip()
    api_key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "accounts/fireworks/models/llama-v3p1-8b-instruct").strip()
    provider = os.getenv("LLM_PROVIDER", "fireworks").strip()
    if not api_key:
        raise RuntimeError("LLM_API_KEY is missing. Add it to .env or the notebook environment.")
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
            raise ValueError("The model did not return JSON.")
        return json.loads(raw[start : end + 1])


def _demo_analysis(report_text: str) -> dict[str, Any]:
    lower = report_text.lower()
    findings = []
    patterns = [
        ("invasive ductal carcinoma", "Invasive ductal carcinoma is stated in the report."),
        ("estrogen receptor", "An estrogen-receptor result is included."),
        ("progesterone receptor", "A progesterone-receptor result is included."),
        ("her2", "A HER2 result is mentioned."),
        ("ki-67", "A Ki-67 result is mentioned."),
    ]
    for needle, finding in patterns:
        if needle in lower:
            findings.append({
                "finding": finding,
                "source_quote": needle,
                "document": "uploaded report",
                "page": 1,
                "confidence": "medium",
            })

    missing = []
    checks = [
        ("lymph node", "Lymph-node assessment"),
        ("stage", "Clinical or pathological stage"),
        ("margin", "Surgical-margin information"),
        ("imaging", "Current breast imaging report"),
    ]
    for needle, label in checks:
        if needle not in lower:
            missing.append({
                "item": label,
                "status": "not found",
                "why_it_matters": "It can affect referral preparation and which services should review the case.",
                "next_question": f"Is {label.lower()} available, pending, or not yet requested?",
            })

    return {
        "plain_language_summary": "The uploaded material contains breast-cancer-related pathology information. This fallback preview organises only terms it can detect and requires clinician confirmation.",
        "confirmed_findings": findings,
        "missing_or_unclear_information": missing,
        "recommended_specialists": [
            {"specialist": "Breast surgical oncology", "reason": "Review of the pathology and local breast findings.", "human_review_required": True},
            {"specialist": "Medical oncology", "reason": "Review of biomarker information and overall care pathway.", "human_review_required": True},
            {"specialist": "Breast pathology review", "reason": "Confirmation of pathology and biomarker documentation.", "human_review_required": True},
        ],
        "questions_for_the_doctor": [
            "Which findings in these documents are confirmed, and which are still pending?",
            "Are any original pathology slides, blocks, or imaging files needed for a second opinion?",
            "Which specialists should review the case first?",
        ],
        "next_steps": [
            "Collect the complete pathology and imaging records.",
            "Request a human review by a qualified breast-cancer care team.",
            "Confirm referral requirements directly with the selected centre.",
        ],
        "navigation_priority": "prompt human follow-up",
        "hospital_requirements": [
            "breast surgery", "medical oncology", "pathology review", "breast imaging", "multidisciplinary tumour board"
        ],
        "confidence_and_limitations": [
            "Fallback mode is active because a live model key is not configured or the API call failed.",
            "The preview does not diagnose or recommend treatment.",
        ],
    }


def analyze_report(report_text: str, patient_context: dict[str, str]) -> tuple[dict[str, Any], dict[str, str]]:
    try:
        client, model, provider = _client()
        user_prompt = f"""
PATIENT CONTEXT
Country: {patient_context.get('country', 'Not provided')}
Preferred language: {patient_context.get('language', 'English')}
Navigation goal: {patient_context.get('goal', 'Referral preparation')}
Destination preference: {patient_context.get('destination', 'No preference')}

UPLOADED DOCUMENT TEXT
{report_text[:50000]}
""".strip()
        response = client.chat.completions.create(
            model=model,
            temperature=0.1,
            max_tokens=3000,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw = response.choices[0].message.content or ""
        result = apply_safety_layer(_extract_json(raw))
        meta = {"mode": "live", "provider": provider, "model": model}
        return result, meta
    except Exception as exc:
        result = apply_safety_layer(_demo_analysis(report_text))
        meta = {"mode": "fallback", "provider": "local safety preview", "model": "rule-based", "error": str(exc)}
        return result, meta
