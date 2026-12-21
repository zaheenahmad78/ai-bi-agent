# Lead Automation System for Company X

Classifies inbound sales leads into **Hot / Warm / Cold** using an LLM with **validated structured output**, generates a personalized reply, and routes **low-confidence leads to a human review queue**.

## Live Demo

| | Link |
|---|---|
| Backend API (Swagger) | https://automation-ai-workflow-lead-classifier.onrender.com/docs |
| Source code | https://github.com/zaheenahmad78/automation-ai-workflow-lead-classifier |

> The backend runs on a free Render instance, so the first request after a period of inactivity can take ~30–60 seconds.

## Screenshots
![Dashboard](docs/dashboard.png)
![Review queue](docs/review-queue.png)

## Features

- **Validated structured output**: Groq `openai/gpt-oss-20b` is called with `response_format={"type": "json_schema", "strict": true}` — strict schema forces the model to always return schema-valid JSON (no more "invalid JSON crashes the request").
- **Pydantic validation**: the LLM output is parsed with `LLMClassification.model_validate_json()` instead of `json.loads()`. If the output still fails validation or the model is unreachable, the service retries with error feedback (up to 3 attempts) and finally falls back to a safe low-confidence classification.
- **Confidence score** in every response: 0–1, produced by the LLM as part of the structured output.
- **Human-in-the-loop review**: leads with `confidence < 0.7` (or any fallback) are flagged `needs_review: true` / `review_status: "pending"` instead of being auto-processed. Humans can `approve`, `edit` or `reject` them through dedicated endpoints.
- **API key protection**: `GET /api/v1/leads/` and all review endpoints require an `x-api-key` header (`ADMIN_API_KEY` in `.env`). `POST /api/v1/leads/` stays public for lead intake.
- **Evaluation harness**: run the classifier against **50 labelled leads** and get accuracy + per-class precision / recall / F1.
- **n8n integration**: n8n workflow posts leads to `POST /api/v1/leads/` and can poll `GET /api/v1/leads/pending-review` to notify a human reviewer (Slack/email).
- **Next.js dashboard**: shows classified leads with category, reply, confidence, and review status.

## Tech Stack

FastAPI, Pydantic v2, Groq (OpenAI-compatible API), Next.js, n8n, pytest, Render.

## Architecture

```
n8n webhook ──► FastAPI (/api/v1/leads/)
                     │
                     ▼
              Groq LLM (openai/gpt-oss-20b, strict JSON schema)
                     │
                     ▼
              Pydantic LLMClassification (category, reply, confidence)
                     │
       confidence < 0.7 or fallback?
        ┌────────────┴────────────┐
        ▼                         ▼
  auto-approved            needs_review = true
  review_status = auto     review_status = pending
        │                         │
        └──────────┬──────────────┘
                   ▼
             leads.json (single-file store)
                   │
        ┌──────────┴────────────┐
        ▼                       ▼
   Next.js dashboard     Human review queue
                         (GET /pending-review,
                          POST /{id}/review)
```

## API Endpoints

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `/api/v1/leads/` | public | Submit a new lead, get classification + reply + confidence |
| GET | `/api/v1/leads/` | `x-api-key` | List all leads |
| GET | `/api/v1/leads/pending-review` | `x-api-key` | List leads awaiting human review |
| POST | `/api/v1/leads/{id}/review` | `x-api-key` | `{"action": "approve"\|"edit"\|"reject"}` |

### Review decisions

- `{"action": "approve"}` → marks the LLM classification as correct.
- `{"action": "edit", "category": "Hot", "reply": "...", "confidence": 0.9}` → overrides the classification and reply.
- `{"action": "reject"}` → marks the lead as rejected.

All three clear `needs_review` and update `review_status`.

## Example lead

```bash
curl -X POST http://127.0.0.1:8000/api/v1/leads/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Ambiguous",
    "email": "amb@test.com",
    "message": "not sure yet, maybe next quarter, depends on pricing",
    "source": "website"
  }'
```

Response (excerpt):

```json
{
  "id": 10,
  "category": "Warm",
  "reply": "Thanks for reaching out...",
  "confidence": 0.6,
  "fallback": false,
  "needs_review": true,
  "review_status": "pending",
  "thread_id": "2a20b6cf-31f6-4bb5-8a79-25dd8960eb45"
}
```

Approve it:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/leads/10/review \
  -H "x-api-key: dev-secret" \
  -H "Content-Type: application/json" \
  -d '{"action": "approve"}'
```

## Evaluation

Evaluated the classifier on **50 labelled leads** (17 Hot, 16 Warm, 17 Cold) using `openai/gpt-oss-20b`:

| Metric | Value |
|---|---|
| Overall accuracy | **92.00%** (46/50) |
| Auto-approved accuracy (confidence ≥ 0.7) | **91.11%** (41/45) |
| Fallback rate | 0% (0/50) |

Per-class F1:

| Class | Precision | Recall | F1 |
|---|---|---|---|
| Hot | 1.00 | 0.76 | 0.87 |
| Warm | 0.81 | 1.00 | 0.89 |
| Cold | 1.00 | 1.00 | 1.00 |

All 4 errors were `Hot → Warm` misclassifications — the two categories overlap on messages like *"Send proposal and invoice details today"* (gold: Hot, predicted: Warm with confidence 0.70).

Reproduce:

```bash
cd backend
python -m eval.run_eval
```

The script sleeps 7 seconds between calls to stay within Groq's free-tier 10 RPM limit, so a full run takes ~6 minutes.

## Run locally

1. Copy `.env.example` to `.env` and set:
   ```
   GROQ_API_KEY=<your Groq API key>
   ADMIN_API_KEY=dev-secret
   ```

2. Install and start the backend:
   ```bash
   cd backend
   pip install -r requirements.txt
   python -m uvicorn app.main:app --reload
   ```
   Swagger at http://127.0.0.1:8000/docs.

3. Start the frontend in a second terminal:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open http://localhost:3000.

4. (Optional) import the n8n workflow from `n8n-workflow.json.json` and point its HTTP node to `http://127.0.0.1:8000/api/v1/leads/`.

## Deployment

| Part | Platform | Notes |
|---|---|---|
| Backend | Render (Python web service) | Set `GROQ_API_KEY`, `ADMIN_API_KEY` env vars |
| Frontend | Vercel (root directory `frontend`) | Set `NEXT_PUBLIC_API_URL` |
| Storage | `leads.json` on disk | Fine for a take-home; swap for Postgres in production |

Set `ADMIN_API_KEY` on Render — the frontend must send it as `x-api-key` on the lead list and review calls. `POST /api/v1/leads/` stays public for the n8n webhook.

## Tests

```bash
cd backend
pytest test_structured_output.py -v
```

18 tests covering:

- the strict JSON schema (required fields, `additionalProperties: false`)
- `LLMClassification` validation (missing fields, wrong enum, out-of-range confidence)
- the retry loop (validation errors and `OpenAIError` are retried with feedback)
- the fallback path (after 3 failed attempts, a safe Cold / confidence 0 lead is returned)
- end-to-end `/api/v1/leads/` behaviour with a mocked LLM

## Roadmap

- Persistent review queue in Postgres instead of `leads.json`
- LangGraph `interrupt()` for the human review step (currently a queue-based HITL)
- Few-shot examples per class to push Hot recall above 0.76
- Multi-label classification (e.g. "Hot + Enterprise")
