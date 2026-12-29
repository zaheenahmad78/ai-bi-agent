# AI Business Intelligence Agent

> Project history: first built in 2024, rebuilt in 2026 with a LangGraph agent, sqlglot SQL validation, a read-only Postgres role and an evaluation set.

Ask questions about your business data in plain English and get an AI-written insight, the generated SQL, and an interactive chart.

## Live Demo

| | Link |
|---|---|
| Web app | https://ai-bi-agent-gamma.vercel.app |
| API docs (Swagger) | https://ai-bi-agent-turx.onrender.com/docs |
| Source code | https://github.com/zaheenahmad78/ai-bi-agent |

To try it, open the web app, register an account and ask a question.

> The backend runs on a free instance, so the first request after a period of inactivity can take about a minute.

## Screenshots
![Dashboard](docs/dashboard.png)
![Blocked query](docs/blocked.png)

## Features
- Natural language to SQL (Groq LLM, OpenAI-compatible API)
- AI-written business insights from the query result. Key figures (highest, lowest, largest rise or drop, change over the period) are computed in plain Python and passed to the model, so the model does not do the arithmetic
- LangGraph agent: retrieve schema, generate SQL, validate, execute, write insight. If the SQL is wrong or fails, the error goes back to the model for up to 3 attempts
- Schema retrieval: only the tables relevant to the question are sent to the model (8 tables, keyword-weighted match plus foreign-key join paths)
- Safe by design, in layers:
  1. SQL is parsed with sqlglot (not regex): single SELECT only, table allow-list, no system tables, no server-info functions, no recursive CTEs
  2. Queries run as a separate read-only Postgres role (`bi_readonly`) that can only SELECT the business tables, never `users` or `query_history`
  3. Read-only transaction, 5s timeout and a 500-row cap enforced in code
- Rate limiting on Redis (falls back to memory if Redis is down): 10 questions per user per minute, a daily global cap, and a per-IP limit on login and register
- Auto chart selection (Bar / Line / Pie) with manual switch
- JWT authentication (register, login, logout)
- Per-user query history, click to re-run

## Tech Stack
FastAPI, LangGraph, sqlglot, PostgreSQL, Redis, SQLAlchemy, Docker Compose, React (Vite), Plotly.js, pytest, GitHub Actions

## Deployment

| Part | Platform |
|---|---|
| Frontend | Vercel (root directory `frontend`, env `VITE_API_URL`) |
| Backend | Render (Docker web service) |
| Database | Render PostgreSQL |

On Render, set `READONLY_DB_PASSWORD` and `READONLY_DATABASE_URL` (same database, user `bi_readonly`). Without them the app still works but uses the main database user, so layer 2 is off.

If you deploy your own copy, add your frontend URL to `allow_origins` in `backend/app/main.py`.

## Run locally

1. Copy `.env.example` to `.env`, fill in the values and add your Groq API key as `OPENAI_API_KEY`.
2. Start backend, database and Redis:
   ```bash
   docker compose up --build
   ```
   The backend runs `setup_db.py` on start: it creates the tables, loads sample data and creates the read-only role.
3. Start the frontend in a second terminal:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. Open http://localhost:5173, register an account and ask a question.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Create an account |
| POST | `/auth/login` | Log in and get a token |
| POST | `/query/` | Ask a question |
| GET | `/query/history` | View your past questions |

## Example questions
- Which product generated highest revenue?
- Monthly revenue trend
- Top 5 customers by total spending
- Total orders per city

## Tests and evaluation

```bash
cd backend
pip install -r requirements-dev.txt
# needs a Postgres, e.g. DATABASE_URL=postgresql://postgres:postgres@localhost:5432/bi_test
pytest
```

The tests use a real Postgres and a fake LLM, so they need no API key. They cover the validator (40+ unsafe queries), the read-only role, the retry loop, schema retrieval, the insight figures, rate limiting and the API. GitHub Actions runs them on every push.

Measuring the real model: `python -m eval.run_eval` asks the 30 questions in `backend/eval/questions.json`, compares each result with a hand-written gold SQL and records accuracy and latency in `backend/eval/results_*.md`. Run it with `--no-retrieval` to send the full schema instead.

| | Correct | Avg latency | Median |
|---|---|---|---|
| Schema retrieval | 29/30 | 2.5 s | 2.1 s |
| Full schema | 29/30 | 2.7 s | 2.1 s |

Model: openai/gpt-oss-20b, 30-question internal set, single run (2026-12-13). Both modes missed the same question (#5, "Which city has the most customers?"): the model returned the full ranked city list while the gold query expects only the top city (LIMIT 1). Full per-question results are in `backend/eval/results_retrieval.md` and `backend/eval/results_full_schema.md`.


## Roadmap
CSV/PDF export, forecasting, schema retrieval with embeddings.
