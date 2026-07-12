from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


Confidence = Literal["high", "medium", "low"]
GapStatus = Literal["not found", "unclear", "conflicting"]
ReadinessStatus = Literal["present", "missing", "unclear", "not applicable"]
Priority = Literal["routine", "prompt human follow-up", "urgent human review"]


class Finding(BaseModel):
    model_config = ConfigDict(extra="ignore")

    finding: str = Field(min_length=3, max_length=600)
    category: str = Field(default="other", max_length=80)
    source_quote: str = Field(min_length=1, max_length=900)
    document: str = Field(min_length=1, max_length=260)
    page: int = Field(default=1, ge=1, le=500)
    confidence: Confidence = "medium"
    evidence_type: Literal["direct", "interpreted"] = "direct"


class Gap(BaseModel):
    model_config = ConfigDict(extra="ignore")

    item: str = Field(min_length=3, max_length=260)
    status: GapStatus
    why_it_matters: str = Field(min_length=3, max_length=700)
    next_question: str = Field(min_length=3, max_length=500)


class Specialist(BaseModel):
    model_config = ConfigDict(extra="ignore")

    specialist: str = Field(min_length=3, max_length=160)
    reason: str = Field(min_length=3, max_length=600)
    human_review_required: bool = True


class ReadinessCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")

    key: str = Field(min_length=2, max_length=80)
    status: ReadinessStatus
    evidence: str = Field(default="", max_length=700)


class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    plain_language_summary: str = Field(min_length=10, max_length=1800)
    confirmed_findings: list[Finding] = Field(default_factory=list, max_length=30)
    missing_or_unclear_information: list[Gap] = Field(default_factory=list, max_length=30)
    readiness_checklist: list[ReadinessCheck] = Field(default_factory=list, max_length=20)
    recommended_specialists: list[Specialist] = Field(default_factory=list, max_length=12)
    questions_for_the_doctor: list[str] = Field(default_factory=list, max_length=20)
    next_steps: list[str] = Field(default_factory=list, max_length=15)
    navigation_priority: Priority = "prompt human follow-up"
    hospital_requirements: list[str] = Field(default_factory=list, max_length=20)
    red_flags_for_human_review: list[str] = Field(default_factory=list, max_length=12)
    confidence_and_limitations: list[str] = Field(default_factory=list, max_length=12)
