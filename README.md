# EconOS

Multi-agent economic research pipeline: Planner → Economic/Market (parallel) → Analysis → Report, with a React UI and AgentHog tracing.

## Requirements

- Python 3.11+
- Node.js 18+
- No Docker needed (compose is incomplete; run locally)

## Setup

### Backend

```bash
cd backend
cp .env.example .env   # if you don't already have .env
pip install -r requirements.txt
```

Edit `.env`:

| Variable | Required | Notes |
|----------|----------|-------|
| `NVIDIA_API_KEY` | Yes | NVIDIA Integrate API key |
| `NVIDIA_MODEL` | No | Defaults to `meta/llama-3.1-8b-instruct` |
| `FRED_API_KEY` | No | Use `mock` for fake macro data, or a real FRED key |
| `AGENTOS_API_KEY` | For tracing | From https://app.theagentos.space |
| `AGENTOS_WORKSPACE_ID` | For tracing | Same dashboard |
| `AGENTOS_ENDPOINT` | No | Defaults to `https://api.theagentos.space` |

```bash
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — the UI calls the API at `http://localhost:8000`.

## How it works

1. You submit a research question in the UI.
2. **Planner** (LLM) chooses MACRO / MARKET / both and which series/tickers to fetch.
3. **Economic** and **Market** agents fetch FRED / Yahoo Finance + search data in parallel.
4. **Analysis** (LLM) synthesizes bull/bear cases and risks.
5. **Report** (LLM) formats a cited markdown report.
6. Progress streams over SSE; the report is stored in SQLite (`backend/econos.db`).

Traces (when AgentHog env vars are set) appear at https://app.theagentos.space/traces.
