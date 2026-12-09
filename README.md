# EconOS

Evidence-staged multi-agent economic research: Planner → Acquisition → Interpreters → Gate → Analyst → Critic → Report.

Internship project at AgentOS (San Francisco, virtual, August 2026). Case study: [beyondthebasics.me/projects/econ-os](https://beyondthebasics.me/projects/econ-os).

## Requirements

- Python 3.11+
- Node.js 18+

## Setup

### Backend

```bash
cd backend
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

| Variable | Required | Notes |
|----------|----------|-------|
| `NVIDIA_API_KEY` | Yes | NVIDIA Integrate API key |
| `NVIDIA_MODEL` | No | Defaults to `meta/llama-3.1-8b-instruct` |
| `FRED_API_KEY` | No | Use `mock` for fake macro data |
| `AGENTOS_API_KEY` / `AGENTOS_WORKSPACE_ID` | For tracing | https://app.theagentos.space |
| `MEMORY_ENABLED` | No | Default `false` (memory hooks no-op) |

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Architecture (MVP+)

1. **Planner** — semantic evidence requests (no FRED IDs)
2. **Acquisition runtime** — adapters map families/tickers → tools → immutable `RawObservation`s
3. **Interpreters** (parallel) — Macro / Markets / Policy / Company
4. **Sufficiency gate** — rules only; bounded gap loops via `ExecutionPolicy`
5. **Economic Analyst** — synthesis + claims (no confidence scores)
6. **Contrarian Critic** — hedges + calibrated confidence (`NEEDS_REVIEW` if low)
7. **Report template** — deterministic markdown with claim→finding→observation lineage

Traces (when AgentHog env set): https://app.theagentos.space/traces

## Eval

```bash
cd backend
python -m app.eval.harness          # unit checks
python -m app.eval.harness --live   # live LLM fixtures (needs API keys)
```
