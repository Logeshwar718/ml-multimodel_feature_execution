-- Dynamic Feature Execution Engine — PostgreSQL Schema
-- Stores execution history, feature timings, and model results for audit/analytics

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─────────────────────────────────────────────────────────
-- Execution Sessions
-- Each call to POST /execute creates one row
-- ─────────────────────────────────────────────────────────
CREATE TABLE execution_sessions (
    id               UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    models_requested TEXT[]       NOT NULL,
    user_data        JSONB        NOT NULL,
    total_features   INT          NOT NULL DEFAULT 0,
    cache_hits       INT          NOT NULL DEFAULT 0,
    parallel_waves   INT          NOT NULL DEFAULT 0,
    max_parallel     INT          NOT NULL DEFAULT 0,
    total_time_ms    FLOAT        NOT NULL DEFAULT 0,
    inference_ms     FLOAT        NOT NULL DEFAULT 0,
    cache_hit_rate   FLOAT        NOT NULL DEFAULT 0,
    had_errors       BOOLEAN      NOT NULL DEFAULT FALSE
);

-- ─────────────────────────────────────────────────────────
-- Feature Timings
-- One row per feature per session
-- ─────────────────────────────────────────────────────────
CREATE TABLE feature_timings (
    id              UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id      UUID        NOT NULL REFERENCES execution_sessions(id) ON DELETE CASCADE,
    feature_name    TEXT        NOT NULL,
    execution_ms    FLOAT       NOT NULL DEFAULT 0,
    from_cache      BOOLEAN     NOT NULL DEFAULT FALSE,
    wave_index      INT         NOT NULL DEFAULT 0,
    had_error       BOOLEAN     NOT NULL DEFAULT FALSE,
    error_message   TEXT,
    computed_value  JSONB,
    computed_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_feature_timings_session ON feature_timings(session_id);
CREATE INDEX idx_feature_timings_name    ON feature_timings(feature_name);

-- ─────────────────────────────────────────────────────────
-- Model Results
-- One row per model per session
-- ─────────────────────────────────────────────────────────
CREATE TABLE model_results (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id  UUID        NOT NULL REFERENCES execution_sessions(id) ON DELETE CASCADE,
    model_name  TEXT        NOT NULL,
    output_data JSONB       NOT NULL DEFAULT '{}',
    had_error   BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_model_results_session ON model_results(session_id);
CREATE INDEX idx_model_results_model   ON model_results(model_name);

-- ─────────────────────────────────────────────────────────
-- Aggregate Metrics View (optional convenience view)
-- ─────────────────────────────────────────────────────────
CREATE VIEW session_summary AS
SELECT
    s.id,
    s.created_at,
    s.models_requested,
    s.total_features,
    s.cache_hits,
    s.cache_hit_rate,
    s.total_time_ms,
    s.parallel_waves,
    COUNT(ft.id)      AS feature_count,
    AVG(ft.execution_ms) FILTER (WHERE NOT ft.from_cache) AS avg_compute_ms
FROM execution_sessions s
LEFT JOIN feature_timings ft ON ft.session_id = s.id
GROUP BY s.id;
