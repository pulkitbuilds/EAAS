# EvalForge: Production-Grade Evaluation-as-a-Service (EaaS)

EvalForge is a multi-tenant Evaluation-as-a-Service platform for continuous evaluation, regression gating, and observability of LLMs, RAG pipelines, and AI Agents.

## Architecture
- **Control Plane (`backend/app/api`)**: Modular FastAPI monolith with RBAC, API key hashing, Fernet secret encryption, and tenant-scoped SQLAlchemy 2.0 + PostgreSQL RLS.
- **Data Plane (`backend/app/orchestrator` & `backend/app/engine`)**: Celery + Redis chord fan-out, LiteLLM multi-provider gateway, isolated Python sandbox, and built-in Deterministic, LLM-as-a-Judge, RAG, and Agent evaluators.
- **Dashboard (`frontend/`)**: Next.js 14 App Router + Tailwind CSS + Recharts observability UI.
- **SDK & CLI (`sdk/`)**: `eaas-sdk` Python client and `eaas-cli run-gate` for CI/CD regression gates.

## Quick Start (Docker Compose)
```bash
cp .env.example .env
docker compose up --build
```
- API Docs: `http://localhost:8000/docs`
- Dashboard: `http://localhost:3000`
- MinIO Console: `http://localhost:9001`
