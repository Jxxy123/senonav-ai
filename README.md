# SenoNav AI

**From complex cancer reports to the right care team.**

SenoNav AI is an AMD-powered, patient-facing breast-cancer care-navigation prototype. It converts fragmented, de-identified medical records into an evidence-linked Care Passport, identifies referral gaps, maps required care capabilities, and prepares patients for human-led referrals or second opinions.

## What makes it different

- Page-linked evidence instead of a generic report summary
- A referral-readiness indicator based on document completeness—not disease severity
- A Care Capability Graph before any hospital is shown
- Transparent centre matching based on verified service capabilities
- Human-in-the-loop safety boundaries
- Downloadable Care Passport

## Safety boundary

SenoNav does **not** diagnose cancer, prescribe treatment, estimate prognosis, or rank a doctor/hospital as “best.” It is an educational and referral-preparation tool.

## Quick local run

```bash
python -m venv .venv
source .venv/bin/activate      # Linux/macOS
# .venv\Scripts\activate     # Windows PowerShell
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Open `http://localhost:8501`.

## Fireworks configuration

Fireworks is OpenAI-compatible. Add your hackathon credentials to `.env`:

```env
LLM_PROVIDER=fireworks
LLM_BASE_URL=https://api.fireworks.ai/inference/v1
LLM_API_KEY=YOUR_KEY
LLM_MODEL=accounts/fireworks/models/llama-v3p1-8b-instruct
```

Replace the model ID with the exact serverless model available in your Fireworks account if needed.

## AMD MI300X / local vLLM option

Launch an OpenAI-compatible vLLM endpoint on the AMD VM, then switch:

```env
LLM_PROVIDER=amd-vllm
LLM_BASE_URL=http://127.0.0.1:8000/v1
LLM_API_KEY=not-needed
LLM_MODEL=Qwen/Qwen2.5-7B-Instruct
```

## Docker

```bash
docker build -t senonav-ai:latest .
docker run --env-file .env -p 8501:8501 senonav-ai:latest
```

## Data notes

The included hospital records are a small demonstration dataset sourced from official institutional pages. SenoNav does not claim outcome superiority. Capabilities, referrals, appointments, prices and international-patient procedures must be reconfirmed directly.
