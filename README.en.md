# EduAgent — Multi-Agent Teaching Assistant for IT Education and Training

Undergraduate graduation project: a multi-agent teaching assistance system built with **LangChain + LangGraph + FastAPI + DeepSeek + Milvus + PostgreSQL + Vue 3**.

## Features (current code)

- **Shared infrastructure**: configuration, structured logging, exception hierarchy, LLM Factory, three-level retry/fallback, JWT authentication.
- **Resume Review Agent** (LangGraph fan-out/fan-in): PDF parsing (including two-column layout), structured extraction, six-dimension parallel scoring, issue diagnosis, summary, persistence, REST APIs.
- **RAG QA Agent** (LangGraph conditional graph + memory): knowledge base building (BGE-M3 dense+sparse embeddings → Milvus), hybrid retrieval with WeightedRanker, BGE-Reranker Top-3 reranking, confidence routing, HyDE / Multi-Query, MCP web search fallback, multi-turn memory and summarization, sync / SSE / history APIs.
- **Unified entry & Orchestrator (initial)**: rule-based pre-filter, LLM intent routing, SSE event dispatch, single-agent and pipeline planning.
- **Vue 3 frontend**: login, dashboard, QA chat, resume review, unified assistant, page shells for exam/interview/teacher views.

> Exam grading Agent and Mock Interview Agent are planned and not implemented in the current code.

## Quick Start

See [README.md](README.md) (Chinese) for full setup instructions: environment variables (`.env.example`), `docker compose up -d`, `scripts/init_milvus.py`, `scripts/build_knowledge_base.py`, `scripts/seed_data.py`, `uvicorn backend.main:app --port 8000`, and `npm install && npm run dev` in `frontend/`.

No secrets, model weights, `node_modules`, or personal resume PDFs are committed to this repository.
