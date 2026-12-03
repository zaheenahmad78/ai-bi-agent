# AI Business Intelligence Agent

Ask questions about your business data in plain English and get an AI-written insight, the generated SQL, and an interactive chart.

## Screenshots
![Dashboard](docs/dashboard.png)
![Blocked query](docs/blocked.png)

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

## Run locally

1. Copy .env.example to .env and add your Groq API key.
2. Start backend, database and Redis: docker compose up --build
3. Start the frontend: cd frontend, npm install, npm run dev
4. (Optional) Load sample data:
   docker cp backend/seed_data.py bi_backend:/app/seed_data.py
   docker exec bi_backend python seed_data.py
5. Open http://localhost:5173, register an account and ask a question.

## Example questions
- Which product generated highest revenue?
- Monthly revenue trend
- Top 5 customers by total spending
- Total orders per city

## Roadmap
CSV/PDF export, forecasting, deployment.


