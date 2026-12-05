# AI Business Intelligence Agent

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
- AI-written business insights from the query result
- Safe by design: only read-only SELECT queries, table allow-list, blocked write keywords, read-only DB transaction and 5s timeout
- Auto chart selection (Bar / Line / Pie) with manual switch
- JWT authentication (register, login, logout)
- Per-user query history, click to re-run

## Tech Stack
FastAPI, PostgreSQL, Redis, SQLAlchemy, Docker Compose, React (Vite), Plotly.js

## Deployment

| Part | Platform |
|---|---|
| Frontend | Vercel (root directory `frontend`, env `VITE_API_URL`) |
| Backend | Render (Docker web service) |
| Database | Render PostgreSQL |

If you deploy your own copy, add your frontend URL to `allow_origins` in `backend/app/main.py`.

## Run locally

1. Copy `.env.example` to `.env`, fill in the values and add your Groq API key as `OPENAI_API_KEY`.
2. Start backend, database and Redis:
   ```bash
   docker compose up --build
   ```
3. Start the frontend in a second terminal:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. (Optional) Load sample data:
   ```bash
   docker cp backend/seed_data.py bi_backend:/app/seed_data.py
   docker exec bi_backend python seed_data.py
   ```
5. Open http://localhost:5173, register an account and ask a question.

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

## Roadmap
CSV/PDF export, forecasting.
