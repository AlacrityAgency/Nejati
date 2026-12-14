-- T1.1: Core IAM & FinOps Schema (core_iam_finops)
-- Monetary columns strictly use BIGINT (micros), NEVER FLOAT/DOUBLE PRECISION.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS core_iam_finops;

-- 1. Projects registry (10+ isolated project workspaces)
CREATE TABLE IF NOT EXISTS core_iam_finops.projects (
    project_id          UUID PRIMARY KEY,
    project_code        VARCHAR(32) UNIQUE NOT NULL,
    db_schema_name      VARCHAR(63) UNIQUE NOT NULL,
    project_title_fa    VARCHAR(200) NOT NULL,
    inbox_unc_path      TEXT NOT NULL,
    pbirs_report_path   TEXT NOT NULL,
    input_quota_bytes   BIGINT NOT NULL DEFAULT 5368709120, -- 5 GB default per project
    active_version_id   UUID NULL,
    speckle_project_id  VARCHAR(64) NULL,
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Users (Argon2id hash only, no plaintext passwords)
CREATE TABLE IF NOT EXISTS core_iam_finops.users (
    user_id                 UUID PRIMARY KEY,
    username                VARCHAR(64) UNIQUE NOT NULL,
    password_argon2_hash    TEXT NOT NULL,
    must_change_password    BOOLEAN NOT NULL DEFAULT TRUE,
    is_system_admin         BOOLEAN NOT NULL DEFAULT FALSE,
    is_active               BOOLEAN NOT NULL DEFAULT TRUE,
    session_epoch           INT NOT NULL DEFAULT 1,
    created_by              UUID REFERENCES core_iam_finops.users(user_id),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Project memberships (horizontal project + vertical domain RBAC)
CREATE TABLE IF NOT EXISTS core_iam_finops.project_memberships (
    project_id      UUID REFERENCES core_iam_finops.projects(project_id),
    user_id         UUID REFERENCES core_iam_finops.users(user_id),
    role_code       VARCHAR(20) NOT NULL CHECK (role_code IN ('MANAGER', 'OPERATOR', 'VIEWER')),
    allowed_domains TEXT[] NOT NULL DEFAULT ARRAY['4D_PLANNING','5D_COST','PROCUREMENT','CONTRACTS_DOCS'],
    granted_by      UUID NOT NULL REFERENCES core_iam_finops.users(user_id),
    granted_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at      TIMESTAMPTZ NULL,
    PRIMARY KEY (project_id, user_id)
);

-- 4. Iranian LLM provider configurations (switchable from admin panel without code changes)
CREATE TABLE IF NOT EXISTS core_iam_finops.llm_providers (
    provider_code           VARCHAR(50) PRIMARY KEY,
    display_name_fa         VARCHAR(120) NOT NULL,
    base_url                TEXT NOT NULL,
    encrypted_api_key       BYTEA NOT NULL,
    fast_model_name         VARCHAR(80) NOT NULL,
    primary_model_name      VARCHAR(80) NOT NULL,
    tokenizer_calibration   NUMERIC(6,4) NOT NULL DEFAULT 1.0000,
    rate_in_micros_per_1k   BIGINT NOT NULL,
    rate_out_micros_per_1k  BIGINT NOT NULL,
    is_active               BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Per-project periodic token/cost budget ledger (SharedBudget in integer micros)
CREATE TABLE IF NOT EXISTS core_iam_finops.flux_project_budgets (
    project_id          UUID NOT NULL REFERENCES core_iam_finops.projects(project_id),
    period_key          VARCHAR(16) NOT NULL,
    period_start        DATE NOT NULL,
    period_end          DATE NOT NULL,
    cap_micros          BIGINT NOT NULL,
    spent_micros        BIGINT NOT NULL DEFAULT 0,
    reserved_micros     BIGINT NOT NULL DEFAULT 0,
    unknown_micros      BIGINT NOT NULL DEFAULT 0,
    review_floor_micros BIGINT NOT NULL DEFAULT 0,
    hard_stop_reached   BOOLEAN GENERATED ALWAYS AS (
        (spent_micros + reserved_micros + unknown_micros) >= cap_micros
    ) STORED,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (project_id, period_key)
);

-- 6. Append-only call audit receipts & Flux token-reduction telemetry
CREATE TABLE IF NOT EXISTS core_iam_finops.flux_call_receipts (
    receipt_id              UUID PRIMARY KEY,
    project_id              UUID NOT NULL REFERENCES core_iam_finops.projects(project_id),
    period_key              VARCHAR(16) NOT NULL,
    user_id                 UUID NOT NULL REFERENCES core_iam_finops.users(user_id),
    version_id              UUID NULL,
    call_category           VARCHAR(30) NOT NULL CHECK (
        call_category IN ('CHAT', 'PAID_INDEXING', 'RETRY_ESCALATION', 'ZERO_TOKEN_ARTIFACT_OPEN')
    ),
    settlement_status       VARCHAR(20) NOT NULL CHECK (
        settlement_status IN ('RESERVED', 'SETTLED', 'HELD_UNKNOWN', 'RECONCILED', 'ZERO_CALL')
    ),
    provider_code           VARCHAR(50) NOT NULL,
    model_name              VARCHAR(80) NOT NULL,
    raw_baseline_in_local   INT NOT NULL DEFAULT 0,
    flux_rendered_in_local  INT NOT NULL DEFAULT 0,
    full_rewrite_out_est    INT NOT NULL DEFAULT 0,
    saved_artifact_tokens   INT NOT NULL DEFAULT 0,
    provider_input_tokens   INT NULL,
    provider_cached_tokens  INT NULL,
    provider_output_tokens  INT NULL,
    rate_in_micros_per_1k   BIGINT NOT NULL,
    rate_out_micros_per_1k  BIGINT NOT NULL,
    reserved_micros         BIGINT NOT NULL DEFAULT 0,
    settled_cost_micros     BIGINT NULL,
    baseline_equiv_micros   BIGINT NOT NULL DEFAULT 0,
    active_flux_modules     TEXT[] NOT NULL DEFAULT '{}',
    ttft_ms                 INT NULL,
    total_latency_ms        INT NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (project_id, period_key) REFERENCES core_iam_finops.flux_project_budgets(project_id, period_key)
);

CREATE INDEX IF NOT EXISTS idx_receipts_project_created
    ON core_iam_finops.flux_call_receipts (project_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_receipts_settlement_status
    ON core_iam_finops.flux_call_receipts (settlement_status);

-- 7. Security audit logs (append-only, never stores passwords or API keys)
CREATE TABLE IF NOT EXISTS core_iam_finops.security_audit_logs (
    log_id          BIGSERIAL PRIMARY KEY,
    actor_user_id   UUID NOT NULL REFERENCES core_iam_finops.users(user_id),
    target_user_id  UUID NULL,
    project_id      UUID NULL,
    action_type     VARCHAR(50) NOT NULL,
    metadata_json   JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_project_created
    ON core_iam_finops.security_audit_logs (project_id, created_at DESC);
