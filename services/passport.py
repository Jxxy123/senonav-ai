from __future__ import annotations

from datetime import datetime, timezone

from fpdf import FPDF


NAVY = (15, 35, 57)
ROSE = (164, 47, 91)
PALE = (248, 244, 247)
MUTED = (90, 104, 119)
GREEN = (22, 112, 82)
AMBER = (157, 94, 0)


def _safe(value) -> str:
    text = str(value or "")
    replacements = {
        "–": "-",
        "—": "-",
        "’": "'",
        "“": '"',
        "”": '"',
        "✓": "[OK]",
        "•": "-",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class PassportPDF(FPDF):
    def header(self):
        self.set_fill_color(*NAVY)
        self.rect(0, 0, 210, 25, style="F")
        self.set_xy(13, 7)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 17)
        self.cell(0, 7, "SenoNav AI Care Passport", new_x="LMARGIN", new_y="NEXT")
        self.set_x(13)
        self.set_font("Helvetica", "", 8.5)
        self.cell(0, 5, "Evidence-linked referral preparation | Navigation, not diagnosis", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(9)

    def footer(self):
        self.set_y(-13)
        self.set_draw_color(220, 225, 231)
        self.line(13, self.get_y(), 197, self.get_y())
        self.set_y(-11)
        self.set_font("Helvetica", "I", 7.5)
        self.set_text_color(*MUTED)
        self.cell(0, 8, f"SenoNav AI | Page {self.page_no()} | Human clinical review required", align="C")


def _section(pdf: FPDF, title: str):
    pdf.ln(3)
    pdf.set_fill_color(*PALE)
    pdf.set_text_color(*ROSE)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, _safe(title.upper()), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "", 9.4)
    pdf.ln(1.5)


def _bullet(pdf: FPDF, text: str, symbol: str = "-"):
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(0, 5.6, _safe(f"{symbol} {text}"), new_x="LMARGIN", new_y="NEXT")


def _status_color(status: str) -> tuple[int, int, int]:
    if status == "present":
        return GREEN
    if status == "unclear":
        return AMBER
    return ROSE


def generate_care_passport(
    patient: dict,
    analysis: dict,
    matches: list[dict],
    readiness: dict,
    document_stats: dict,
) -> bytes:
    pdf = PassportPDF()
    pdf.set_auto_page_break(auto=True, margin=17)
    pdf.add_page()

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 6, _safe(patient.get("name") or "Case reference not provided"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.8)
    pdf.set_text_color(*MUTED)
    context_line = (
        f"Generated {generated} | Country: {patient.get('country', 'Not provided')} | "
        f"Destination: {patient.get('destination', 'No preference')} | "
        f"Documents/pages: {document_stats.get('documents', 0)}/{document_stats.get('pages', 0)}"
    )
    pdf.multi_cell(0, 5, _safe(context_line), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(3)
    pdf.set_fill_color(245, 248, 251)
    pdf.set_draw_color(220, 225, 231)
    pdf.rect(13, pdf.get_y(), 184, 24, style="DF")
    y = pdf.get_y() + 5
    pdf.set_xy(18, y)
    pdf.set_text_color(*NAVY)
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(30, 8, f"{readiness.get('score', 0)}%")
    pdf.set_xy(50, y)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(0, 5, "Referral-document readiness")
    pdf.set_xy(50, y + 6)
    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(135, 4.2, "Document completeness only. This is not a disease-severity, treatment, or prognosis score.")
    pdf.set_y(y + 22)

    _section(pdf, "Plain-language case brief")
    pdf.multi_cell(0, 5.7, _safe(analysis.get("plain_language_summary", "")), new_x="LMARGIN", new_y="NEXT")

    _section(pdf, "Evidence ledger")
    for item in analysis.get("confirmed_findings", []):
        _bullet(
            pdf,
            f"{item.get('finding')} | {item.get('document')}, page {item.get('page')} | Evidence: {item.get('source_quote')}",
        )

    _section(pdf, "Referral-readiness checklist")
    for row in readiness.get("rows", []):
        color = _status_color(row.get("status", "missing"))
        pdf.set_text_color(*color)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(38, 5.5, _safe(row.get("status", "").upper()))
        pdf.set_text_color(0, 0, 0)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 5.5, _safe(f"{row.get('label')}: {row.get('evidence')}"), new_x="LMARGIN", new_y="NEXT")

    _section(pdf, "Open referral items")
    for item in analysis.get("missing_or_unclear_information", []):
        _bullet(pdf, f"{item.get('item')} ({item.get('status')}): {item.get('next_question')}")

    _section(pdf, "Care-team categories for human review")
    for item in analysis.get("recommended_specialists", []):
        _bullet(pdf, f"{item.get('specialist')}: {item.get('reason')}")

    _section(pdf, "Questions for the clinical team")
    for question in analysis.get("questions_for_the_doctor", []):
        _bullet(pdf, question, symbol="[ ]")

    _section(pdf, "Capability-matched centres")
    for hospital in matches[:3]:
        _bullet(
            pdf,
            f"{hospital['name']} - {hospital['city']}, {hospital['country']} | Service coverage {hospital['match_score']}% | Matched: {', '.join(hospital['matched'])}",
        )

    _section(pdf, "Limitations and safety")
    for limitation in analysis.get("confidence_and_limitations", []):
        _bullet(pdf, limitation)
    pdf.ln(1)
    pdf.set_fill_color(255, 246, 248)
    pdf.set_text_color(105, 48, 70)
    pdf.multi_cell(0, 5.5, _safe(analysis.get("safety_message", "")), fill=True, new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
