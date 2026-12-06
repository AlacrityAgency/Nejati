-- T1.3: Row-Level Security (RLS) & Isolated DB Roles for {SCHEMA_NAME}

-- 1. Create non-superuser read-only application role (cannot bypass RLS)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bim_readonly_app') THEN
        CREATE ROLE bim_readonly_app NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    END IF;
END
$$;

-- 2. Create per-project PBIRS reader role (isolated to this schema's semantic views only)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pbirs_reader_{SCHEMA_NAME}') THEN
        CREATE ROLE pbirs_reader_{SCHEMA_NAME} NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
    END IF;
END
$$;

-- Grant schema usage & SELECT to bim_readonly_app
GRANT USAGE ON SCHEMA {SCHEMA_NAME} TO bim_readonly_app;
GRANT SELECT ON ALL TABLES IN SCHEMA {SCHEMA_NAME} TO bim_readonly_app;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA {SCHEMA_NAME} TO bim_readonly_app;

-- Grant strictly scoped SELECT on semantic views/functions to pbirs_reader_{SCHEMA_NAME}
GRANT USAGE ON SCHEMA {SCHEMA_NAME} TO pbirs_reader_{SCHEMA_NAME};
GRANT SELECT ON {SCHEMA_NAME}.v_4d_delayed_activities TO pbirs_reader_{SCHEMA_NAME};
GRANT SELECT ON {SCHEMA_NAME}.v_5d_cost_summary TO pbirs_reader_{SCHEMA_NAME};
GRANT SELECT ON {SCHEMA_NAME}.v_procurement_overdue_chain TO pbirs_reader_{SCHEMA_NAME};
GRANT SELECT ON {SCHEMA_NAME}.data_versions TO pbirs_reader_{SCHEMA_NAME};
GRANT SELECT ON {SCHEMA_NAME}.dim_calendar TO pbirs_reader_{SCHEMA_NAME};
GRANT EXECUTE ON FUNCTION {SCHEMA_NAME}.fn_cashflow_str_summary(UUID, NUMERIC, VARCHAR, DATE, DATE, VARCHAR, VARCHAR) TO pbirs_reader_{SCHEMA_NAME};

-- 3. Enable & FORCE Row-Level Security on domain-scoped tables
ALTER TABLE {SCHEMA_NAME}.bim_5d_cost_ledger ENABLE ROW LEVEL SECURITY;
ALTER TABLE {SCHEMA_NAME}.bim_5d_cost_ledger FORCE ROW LEVEL SECURITY;

ALTER TABLE {SCHEMA_NAME}.procurement_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE {SCHEMA_NAME}.procurement_items FORCE ROW LEVEL SECURITY;

ALTER TABLE {SCHEMA_NAME}.version_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE {SCHEMA_NAME}.version_documents FORCE ROW LEVEL SECURITY;

ALTER TABLE {SCHEMA_NAME}.saved_artifacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE {SCHEMA_NAME}.saved_artifacts FORCE ROW LEVEL SECURITY;

ALTER TABLE {SCHEMA_NAME}.schedule_activities ENABLE ROW LEVEL SECURITY;
ALTER TABLE {SCHEMA_NAME}.schedule_activities FORCE ROW LEVEL SECURITY;

-- Drop existing policies for idempotency
DROP POLICY IF EXISTS domain_isolation_cost ON {SCHEMA_NAME}.bim_5d_cost_ledger;
DROP POLICY IF EXISTS domain_isolation_proc ON {SCHEMA_NAME}.procurement_items;
DROP POLICY IF EXISTS domain_isolation_docs ON {SCHEMA_NAME}.version_documents;
DROP POLICY IF EXISTS domain_isolation_artifacts ON {SCHEMA_NAME}.saved_artifacts;
DROP POLICY IF EXISTS domain_isolation_schedule ON {SCHEMA_NAME}.schedule_activities;

CREATE POLICY domain_isolation_cost ON {SCHEMA_NAME}.bim_5d_cost_ledger
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );

CREATE POLICY domain_isolation_proc ON {SCHEMA_NAME}.procurement_items
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );

CREATE POLICY domain_isolation_docs ON {SCHEMA_NAME}.version_documents
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );

CREATE POLICY domain_isolation_artifacts ON {SCHEMA_NAME}.saved_artifacts
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );

CREATE POLICY domain_isolation_schedule ON {SCHEMA_NAME}.schedule_activities
    FOR SELECT USING (
        data_domain = ANY(string_to_array(COALESCE(current_setting('app.allowed_domains', true), ''), ','))
    );
