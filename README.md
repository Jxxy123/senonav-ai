# SenoNav AI

> **Evidence-linked breast cancer care navigation — from fragmented records to a referral-ready Care Passport.**

SenoNav AI is a professional patient-to-care navigation prototype designed for breast-cancer referral and second-opinion preparation. It organises pathology, biomarker, imaging, medication, and clinical records into a source-linked case brief; identifies missing or unresolved referral information; maps the capabilities required from the next care team; and exports a structured Care Passport for qualified human review.

SenoNav is **navigation, not diagnosis**. It does not prescribe treatment, estimate prognosis, interpret raw diagnostic images, or rank a doctor or hospital as “best.”

## Product experience

1. **Animated clinical welcome experience** — a polished entry screen introduces the purpose and safety boundary before the workspace opens.
2. **Document intake** — accepts digital PDFs, scanned PDFs, TXT, Markdown, PNG, JPG, JPEG, and WEBP.
3. **Hybrid document reading** — preserves embedded PDF text and renders image-only pages for a vision-capable model.
4. **Evidence ledger** — each confirmed finding carries an exact quote, document name, page number, confidence, and evidence type.
5. **Weighted referral-readiness** — a fixed clinical-document checklist replaces the earlier count-based score.
6. **Referral gap analysis** — separates missing, unclear, and conflicting information without treating missing tests as negative.
7. **Care Capability Graph** — maps the services a human navigator or clinical team should confirm.
8. **Explainable centre matching** — compares required capabilities against a curated institutional dataset without outcome or quality claims.
9. **Professional Care Passport** — exports a structured PDF handoff for appointments and second opinions.

## What changed in the professional edition

- Scanned-PDF and uploaded-image support through multimodal document reasoning
- Page-preserving PDF rendering and image compression
- Pydantic-validated structured AI output
- Fixed weighted readiness checklist with conditional “not applicable” handling
- Safety controls for biopsy-only margin logic, equivocal HER2, genetics referrals, and unsupported stage claims
- Evidence, readiness, escalation, and audit views
- Provider-neutral runtime UI so deployment credentials are not exposed to users
- Medical-grade visual system, responsive layout, and animated entry experience
- Expanded README, Docker health check, and AMD starter notebook

## System architecture

```mermaid
flowchart LR
    U[Patient / Family / Navigator] --> UI[Streamlit Clinical Workspace]
    UI --> G{Guided sample or uploaded records}
    G --> P[Document Intake Service]

    P --> T[Embedded text extraction<br/>PyMuPDF]
    P --> V[Scanned page rendering<br/>Pillow + PyMuPDF]
    T --> B[Page-marked evidence bundle]
    V --> B

    B --> L[OpenAI-compatible reasoning interface]
    L --> Q[AMD MI300X + vLLM + Qwen 2.5 VL<br/>reference deployment]
    L --> R[Compatible remote endpoint<br/>hosted demo option]

    Q --> S[Structured JSON synthesis]
    R --> S
    S --> PV[Pydantic schema validation]
    PV --> SF[Clinical safety layer]
    SF --> E[Evidence ledger]
    SF --> C[Weighted readiness checklist]
    SF --> H[Care capability profile]

    H --> M[Curated hospital capability matcher]
    E --> CP[Care Passport generator]
    C --> CP
    M --> CP
    CP --> X[Downloadable referral handoff PDF]
```

## Evidence and reasoning contract

The AI layer must return valid structured JSON. Confirmed findings require:

- a concise finding;
- a short exact source quote;
- a document name;
- a page number;
- a confidence level; and
- direct-versus-interpreted evidence labelling.

The model is instructed not to infer a negative result from missing information, not to invent stage or treatment recommendations, and not to interpret raw ultrasound, radiology, or pathology imagery. For image-only pages, it may transcribe and organise visible report text.

## Referral-readiness model

The score is based on a fixed weighted checklist:

| Category | Weight |
|---|---:|
| Pathology diagnosis | 15 |
| Laterality | 7 |
| Histology and grade | 11 |
| ER / PR / HER2 profile | 14 |
| HER2 resolution when equivocal | 10 |
| Breast imaging | 10 |
| Axillary assessment | 10 |
| Clinical stage | 8 |
| Pathology slides / blocks availability | 5 |
| Medication and comorbidity summary | 5 |
| Multidisciplinary review | 5 |

`present` receives full credit, `unclear` receives partial credit, `missing` receives no credit, and `not applicable` is excluded from the denominator. The result is **document completeness only**—not disease severity, treatment readiness, or prognosis.

## Reference AMD deployment

The reference path uses an AMD Instinct MI300X, ROCm, vLLM, and the vision-capable Qwen model:

```bash
vllm serve Qwen/Qwen2.5-VL-7B-Instruct \
  --host 127.0.0.1 \
  --port 8000 \
  --max-model-len 8192
```

Configure SenoNav:

```env
LLM_PROVIDER=amd-vllm
LLM_BASE_URL=http://127.0.0.1:8000/v1
LLM_API_KEY=not-needed
LLM_MODEL=Qwen/Qwen2.5-VL-7B-Instruct
```

The application uses an OpenAI-compatible interface, so the public hosted demo can connect to another compatible endpoint without changing the clinical workflow. The UI intentionally displays a provider-neutral live-reasoning status rather than exposing deployment credentials.

## Local setup

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

### Linux / macOS

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Open `http://localhost:8501`.

## Streamlit Community Cloud

1. Push the repository to GitHub.
2. Deploy `app.py` from the `main` branch.
3. Add the runtime values under **App settings → Secrets**.
4. Do not commit `.env` or any API key.

Example secret structure:

```toml
LLM_PROVIDER = "openai-compatible"
LLM_BASE_URL = "https://your-compatible-endpoint.example/v1"
LLM_API_KEY = "your-private-key"
LLM_MODEL = "your-vision-capable-model-id"
MAX_VISION_PAGES = "8"
```

A vision-capable endpoint is required to read scanned medical pages. A text-only Qwen model can analyse digital text PDFs but cannot inspect page images.

## Docker

```bash
docker build -t senonav-ai:latest .
docker run --env-file .env -p 8501:8501 senonav-ai:latest
```

Health endpoint:

```text
http://localhost:8501/_stcore/health
```

## Project structure

```text
senonav-ai/
├── app.py
├── Dockerfile
├── requirements.txt
├── .env.example
├── data/
│   ├── hospitals.json
│   └── sample_report.txt
├── services/
│   ├── ai_navigator.py
│   ├── hospital_matcher.py
│   ├── passport.py
│   ├── readiness.py
│   ├── report_reader.py
│   ├── safety.py
│   └── schemas.py
└── Start_SenoNav_AMD.ipynb
```

## Responsible AI and privacy

- Use only synthetic or properly de-identified records in a public prototype.
- Uploaded files are processed in the active application session; this prototype is not a medical-record repository.
- The configured inference endpoint receives document text and, for scanned pages, compressed page images.
- Do not upload names, IDs, phone numbers, addresses, barcodes, account numbers, or other direct identifiers.
- Outputs require qualified clinical review.
- Institution capabilities, referral requirements, appointments, prices, and international-patient procedures must be reconfirmed directly.

## Hospital data

The included dataset is intentionally small and sourced from official institutional pages. Matching reflects only the coverage of listed service capabilities. It does not measure outcomes, quality, cost, wait time, individual-doctor expertise, or clinical suitability.

## Licence

MIT.
