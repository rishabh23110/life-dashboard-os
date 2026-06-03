# Life Dashboard OS — System Architecture

## Overview

Life Dashboard OS is a multi-tier SaaS application built for 10,000+ concurrent users.

```
┌──────────────────────────────────────────────────────────────┐
│                         CDN / Cloudflare                      │
└───────────────────────────────┬──────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────┐
│                      Nginx (Reverse Proxy)                    │
│              Rate Limiting / SSL Termination                  │
└──────────┬────────────────────────────────────┬──────────────┘
           │                                    │
┌──────────▼──────────┐              ┌──────────▼──────────┐
│   React Frontend    │              │   FastAPI Backend    │
│  (Vite + TypeScript)│              │   (Uvicorn + ASGI)   │
│  Tailwind + ShadCN  │              │   4 workers          │
└─────────────────────┘              └──────┬───────────────┘
                                            │
                        ┌───────────────────┼───────────────────┐
                        │                   │                   │
               ┌────────▼───┐     ┌────────▼───┐     ┌────────▼───┐
               │ PostgreSQL │     │   Redis    │     │  Celery    │
               │  (Primary) │     │  Cache +   │     │  Workers   │
               │  Alembic   │     │  Queue     │     │  + Beat    │
               └────────────┘     └────────────┘     └────────────┘
```

## Component Responsibilities

### Frontend (React + TypeScript)
- **Auth**: Zustand store + sessionStorage for access tokens; refresh via httpOnly cookie
- **Data fetching**: React Query (staleTime 5min, auto-refresh on stale)
- **State**: Zustand for auth and UI preferences (theme, sidebar)
- **Charts**: Recharts with animated transitions
- **Routing**: React Router v6 with protected route guards

### Backend (FastAPI)
- **API versioning**: All routes under `/api/v1/`
- **Auth**: JWT access tokens (15min) + refresh token rotation (30d)
- **Background jobs**: Celery for all async work (data sync, AI insights, reports)
- **Database**: SQLAlchemy 2.0 async ORM with Alembic migrations
- **Caching**: Redis for session data, API response caching
- **Security**: Argon2 passwords, Fernet encryption for OAuth tokens, rate limiting via SlowAPI

### AI Engine
- **Provider**: Gemini 1.5 Flash (primary) / GPT-4o-mini (fallback)
- **RAG**: User-specific data context injected into every prompt
- **Outputs**: Daily summaries, weekly reviews, monthly reports, coach chat
- **Scheduling**: Celery Beat cron jobs (nightly, weekly Monday, monthly 1st)

### Scoring Engine
- **Formulas**: Configurable in `SCORING_CONFIG` dict
- **Scores**: 0-100 normalized using sigmoid-like normalization
- **Updates**: Recomputed nightly by Celery task

## Security Architecture

```
Request → Nginx (rate limit) → FastAPI middleware (headers, timing) →
          Auth (JWT verify) → Route handler → SQLAlchemy ORM (parameterized queries)
```

- OAuth tokens encrypted with Fernet symmetric encryption at rest
- Passwords hashed with Argon2 (memory-hard, resistant to GPU attacks)
- Refresh tokens rotated on every use (prevents token reuse after theft)
- Audit log for all authentication events

## Data Flow — Integration Sync

```
User connects integration → OAuth callback stores encrypted token →
Celery task triggered → Fetch external API → Upsert to DB →
Nightly: compute scores → Generate AI insight → Send notifications
```

## Scaling Considerations

- PostgreSQL connection pooling (20 connections, 40 overflow)
- Redis caching for expensive dashboard queries
- Celery concurrency=4 per worker, horizontally scalable
- Nginx upstream keepalive for backend connections
- Docker Compose for local dev, Kubernetes-ready for production
