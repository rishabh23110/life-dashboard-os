-- Life Dashboard OS — PostgreSQL Schema
-- This is the reference schema. Use Alembic migrations for production changes.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- for full-text search on descriptions

-- ─────────────────────── ENUMS ───────────────────────
CREATE TYPE user_role AS ENUM ('user', 'admin');
CREATE TYPE oauth_provider AS ENUM ('google', 'github');
CREATE TYPE integration_status AS ENUM ('active', 'expired', 'revoked', 'error');
CREATE TYPE score_period AS ENUM ('daily', 'weekly', 'monthly');
CREATE TYPE burnout_risk AS ENUM ('low', 'moderate', 'high', 'critical');
CREATE TYPE expense_category AS ENUM (
    'food', 'transport', 'shopping', 'subscriptions',
    'education', 'bills', 'health', 'entertainment', 'savings', 'other'
);

-- ─────────────────────── USERS ───────────────────────
CREATE TABLE users (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email               VARCHAR(255) UNIQUE NOT NULL,
    username            VARCHAR(100) UNIQUE NOT NULL,
    full_name           VARCHAR(255) NOT NULL,
    hashed_password     VARCHAR(255),
    role                user_role NOT NULL DEFAULT 'user',
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    verification_token  VARCHAR(255),
    avatar_url          TEXT,
    timezone            VARCHAR(50) NOT NULL DEFAULT 'UTC',
    onboarding_completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_users_email_active ON users(email, is_active);

-- ─────────────────────── SESSIONS ───────────────────────
CREATE TABLE sessions (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    refresh_token_hash  VARCHAR(255) UNIQUE NOT NULL,
    ip_address          VARCHAR(45),
    user_agent          TEXT,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    last_used_at        VARCHAR(50),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_sessions_user_id ON sessions(user_id);

-- ─────────────────────── OAUTH ACCOUNTS ───────────────────────
CREATE TABLE oauth_accounts (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider                oauth_provider NOT NULL,
    provider_user_id        VARCHAR(255) NOT NULL,
    access_token_encrypted  TEXT,
    refresh_token_encrypted TEXT,
    token_expires_at        VARCHAR(50),
    scope                   TEXT,
    status                  integration_status NOT NULL DEFAULT 'active',
    extra_data              TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, provider)
);

-- ─────────────────────── CALENDAR EVENTS ───────────────────────
CREATE TABLE calendar_events (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    external_id     VARCHAR(255),
    title           VARCHAR(500) NOT NULL,
    event_type      VARCHAR(50) NOT NULL DEFAULT 'other',
    start_time      TIMESTAMPTZ NOT NULL,
    end_time        TIMESTAMPTZ NOT NULL,
    duration_minutes INTEGER NOT NULL,
    is_all_day      BOOLEAN NOT NULL DEFAULT FALSE,
    calendar_date   DATE NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_calendar_user_date ON calendar_events(user_id, calendar_date);

-- ─────────────────────── GITHUB ACTIVITY ───────────────────────
CREATE TABLE github_activities (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    github_username         VARCHAR(255) NOT NULL,
    activity_date           DATE NOT NULL,
    commits                 INTEGER NOT NULL DEFAULT 0,
    pull_requests           INTEGER NOT NULL DEFAULT 0,
    issues_opened           INTEGER NOT NULL DEFAULT 0,
    issues_closed           INTEGER NOT NULL DEFAULT 0,
    repos_contributed       INTEGER NOT NULL DEFAULT 0,
    lines_added             INTEGER NOT NULL DEFAULT 0,
    lines_deleted           INTEGER NOT NULL DEFAULT 0,
    coding_hours_estimate   FLOAT NOT NULL DEFAULT 0,
    languages               JSONB,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX idx_github_user_date ON github_activities(user_id, activity_date);

-- ─────────────────────── LEETCODE ACTIVITY ───────────────────────
CREATE TABLE leetcode_activities (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    leetcode_username       VARCHAR(255) NOT NULL,
    activity_date           DATE NOT NULL,
    problems_solved         INTEGER NOT NULL DEFAULT 0,
    easy_solved             INTEGER NOT NULL DEFAULT 0,
    medium_solved           INTEGER NOT NULL DEFAULT 0,
    hard_solved             INTEGER NOT NULL DEFAULT 0,
    total_solved_cumulative INTEGER NOT NULL DEFAULT 0,
    acceptance_rate         FLOAT,
    contest_participated    BOOLEAN NOT NULL DEFAULT FALSE,
    contest_rank            INTEGER,
    streak_days             INTEGER NOT NULL DEFAULT 0,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_leetcode_user_date ON leetcode_activities(user_id, activity_date);

-- ─────────────────────── EXPENSE RECORDS ───────────────────────
CREATE TABLE expense_records (
    id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id          UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount           FLOAT NOT NULL,
    currency         VARCHAR(3) NOT NULL DEFAULT 'USD',
    category         expense_category NOT NULL,
    description      VARCHAR(500),
    transaction_date DATE NOT NULL,
    is_recurring     BOOLEAN NOT NULL DEFAULT FALSE,
    source           VARCHAR(50) NOT NULL DEFAULT 'manual',
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_expense_user_date ON expense_records(user_id, transaction_date);

-- ─────────────────────── FITNESS RECORDS ───────────────────────
CREATE TABLE fitness_records (
    id                          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    record_date                 DATE NOT NULL,
    steps                       INTEGER,
    calories_burned             FLOAT,
    active_minutes              INTEGER,
    workout_duration_minutes    INTEGER,
    workout_type                VARCHAR(100),
    sleep_hours                 FLOAT,
    sleep_quality               INTEGER,
    resting_heart_rate          INTEGER,
    weight_kg                   FLOAT,
    source                      VARCHAR(50) NOT NULL DEFAULT 'manual',
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_fitness_user_date ON fitness_records(user_id, record_date);

-- ─────────────────────── USER SCORES ───────────────────────
CREATE TABLE user_scores (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                 UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    period                  score_period NOT NULL,
    period_start            DATE NOT NULL,
    period_end              DATE NOT NULL,
    productivity_score      FLOAT NOT NULL DEFAULT 0,
    focus_score             FLOAT NOT NULL DEFAULT 0,
    learning_score          FLOAT NOT NULL DEFAULT 0,
    health_score            FLOAT NOT NULL DEFAULT 0,
    financial_health_score  FLOAT NOT NULL DEFAULT 0,
    burnout_risk_score      FLOAT NOT NULL DEFAULT 0,
    overall_life_score      FLOAT NOT NULL DEFAULT 0,
    burnout_risk_level      burnout_risk NOT NULL DEFAULT 'low',
    metrics                 JSONB,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX idx_scores_user_period ON user_scores(user_id, period, period_start);

-- ─────────────────────── INSIGHTS ───────────────────────
CREATE TABLE insights (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    period              score_period NOT NULL,
    period_start        DATE NOT NULL,
    title               VARCHAR(255) NOT NULL,
    summary             VARCHAR(2000) NOT NULL,
    recommendations     JSONB,
    highlights          JSONB,
    warnings            JSONB,
    raw_ai_response     TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_insights_user_period ON insights(user_id, period, period_start);

-- ─────────────────────── REPORTS ───────────────────────
CREATE TABLE reports (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    report_type     VARCHAR(50) NOT NULL,
    period_start    DATE NOT NULL,
    period_end      DATE NOT NULL,
    file_path       VARCHAR(500),
    file_size_bytes INTEGER,
    status          VARCHAR(50) NOT NULL DEFAULT 'pending',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─────────────────────── AUDIT LOGS ───────────────────────
CREATE TABLE audit_logs (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID REFERENCES users(id) ON DELETE SET NULL,
    action      VARCHAR(100) NOT NULL,
    resource    VARCHAR(100),
    resource_id VARCHAR(255),
    ip_address  VARCHAR(45),
    user_agent  VARCHAR(500),
    status      VARCHAR(50) NOT NULL DEFAULT 'success',
    details     JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_audit_user_action ON audit_logs(user_id, action);
CREATE INDEX idx_audit_created ON audit_logs(created_at DESC);

-- ─────────────────────── NOTIFICATIONS ───────────────────────
CREATE TABLE notifications (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type        VARCHAR(50) NOT NULL,
    title       VARCHAR(255) NOT NULL,
    message     VARCHAR(1000) NOT NULL,
    is_read     BOOLEAN NOT NULL DEFAULT FALSE,
    sent_email  BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_notifications_user ON notifications(user_id, is_read);

-- ─────────────────────── AUTO-UPDATE TIMESTAMPS ───────────────────────
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN NEW.updated_at = NOW(); RETURN NEW; END;
$$ language 'plpgsql';

DO $$
DECLARE tbl TEXT;
BEGIN
    FOR tbl IN SELECT table_name FROM information_schema.tables
               WHERE table_schema = 'public' AND table_name != 'schema_migrations'
    LOOP
        EXECUTE format('CREATE TRIGGER update_%I_updated_at BEFORE UPDATE ON %I FOR EACH ROW EXECUTE PROCEDURE update_updated_at_column()', tbl, tbl);
    END LOOP;
END $$;
