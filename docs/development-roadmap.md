# Life Dashboard OS — Development Roadmap

## Phase 1 — Foundation (Week 1-2) ✅
- [x] Project structure & Docker Compose
- [x] PostgreSQL schema + Alembic migrations
- [x] FastAPI app skeleton with middleware
- [x] Authentication: Registration, Login, JWT, Refresh Tokens, Token Rotation
- [x] User model, OAuth account model
- [x] `.env` configuration system

## Phase 2 — Core Features (Week 3-4) ✅
- [x] Google Calendar OAuth integration
- [x] GitHub OAuth integration + activity sync
- [x] LeetCode scraper (public GraphQL API)
- [x] Expense tracking (manual + CSV upload)
- [x] Fitness data logging
- [x] Scoring engine (all 7 scores)

## Phase 3 — AI Engine (Week 5) ✅
- [x] Gemini/OpenAI insight generation
- [x] Weekly review generation
- [x] Monthly report generation (PDF)
- [x] AI Life Coach chatbot (RAG over user data)
- [x] Celery Beat scheduling

## Phase 4 — Frontend (Week 6-7) ✅
- [x] React + TypeScript + Vite setup
- [x] TailwindCSS + ShadCN UI components
- [x] Auth pages (Login, Register)
- [x] Onboarding flow
- [x] Overview dashboard with radar chart + trend chart
- [x] Productivity dashboard (GitHub, calendar breakdown)
- [x] Finance dashboard (pie charts, expense form)
- [x] Burnout dashboard with risk indicators
- [x] AI Coach chat interface
- [x] Reports page with PDF download

## Phase 5 — Production Hardening (Week 8) ✅
- [x] Nginx reverse proxy with rate limiting
- [x] Docker Compose (full stack)
- [x] GitHub Actions CI/CD (test + build + deploy)
- [x] Security tests (auth boundaries, SQL injection, XSS)
- [x] Unit tests (scoring engine, security module)
- [x] Integration tests (auth flows, dashboard CRUD)

## Phase 6 — Launch Prep (Upcoming)
- [ ] Email verification flow (SMTP integration)
- [ ] Stripe billing integration
- [ ] Mobile-responsive polish
- [ ] Sentry error monitoring setup
- [ ] Prometheus + Grafana metrics dashboard
- [ ] Production deployment to Railway/Render
- [ ] GDPR cookie consent banner
- [ ] API documentation site (OpenAPI/Swagger hosted)

## Phase 7 — Growth Features
- [ ] Fitness tracker API integrations (Fitbit, Apple Health via CSV)
- [ ] Bank statement parsing (Plaid integration)
- [ ] Goal setting & tracking module
- [ ] Team/shared dashboards
- [ ] Custom scoring formula editor
- [ ] Slack/Discord integration for weekly digest
- [ ] Mobile app (React Native)
