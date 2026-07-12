from __future__ import annotations

from datetime import datetime
from io import BytesIO
import re

from fpdf import FPDF


def _safe(value) -> str:
    text = str(value or "")
    replacements = {
        "–": "-", "—": "-", "’": "'", "“": '"', "”": '"', "✓": "[OK]", "•": "-"
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class PassportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 16)
        self.cell(0, 10, "SenoNav AI Care Passport", ln=True)
        self.set_font("Helvetica", "", 9)
        self.cell(0, 6, "Referral preparation - not a diagnosis or treatment plan", ln=True)
        self.ln(3)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def _section(pdf: FPDF, title: str):
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.multi_cell(0, 7, _safe(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)


def _bullet(pdf: FPDF, text: str):
    pdf.multi_cell(0, 6, _safe(f"- {text}"), new_x="LMARGIN", new_y="NEXT")


def generate_care_passport(patient: dict, analysis: dict, matches: list[dict]) -> bytes:
    pdf = PassportPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, _safe(f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 6, _safe(f"Patient/reference name: {patient.get('name') or 'Not provided'}"), new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 6, _safe(f"Country: {patient.get('country', 'Not provided')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 6, _safe(f"Preferred language: {patient.get('language', 'English')}"), new_x="LMARGIN", new_y="NEXT")

    _section(pdf, "Plain-language document summary")
    pdf.multi_cell(0, 6, _safe(analysis.get("plain_language_summary", "")), new_x="LMARGIN", new_y="NEXT")

    _section(pdf, "Evidence-linked findings")
    for item in analysis.get("confirmed_findings", []):
        _bullet(pdf, f"{item.get('finding')} | Source: {item.get('document')}, page {item.get('page')} | Evidence: {item.get('source_quote')}")

    _section(pdf, "Missing, unclear, or conflicting information")
    for item in analysis.get("missing_or_unclear_information", []):
        _bullet(pdf, f"{item.get('item')} ({item.get('status')}): {item.get('next_question')}")

    _section(pdf, "Suggested care-team categories for human review")
    for item in analysis.get("recommended_specialists", []):
        _bullet(pdf, f"{item.get('specialist')}: {item.get('reason')}")

    _section(pdf, "Questions for the clinical team")
    for question in analysis.get("questions_for_the_doctor", []):
        _bullet(pdf, question)

    _section(pdf, "Capability-matched centres")
    for hospital in matches[:3]:
        _bullet(pdf, f"{hospital['name']} - {hospital['city']}, {hospital['country']} | Match {hospital['match_score']}% | Matched: {', '.join(hospital['matched'])}")

    _section(pdf, "Safety notice")
    pdf.multi_cell(0, 6, _safe(analysis.get("safety_message", "")), new_x="LMARGIN", new_y="NEXT")

    raw = pdf.output()
    return bytes(raw)
