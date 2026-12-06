-- T1.2: Parametric Project Schema Template ({SCHEMA_NAME})
-- Every engineering/document table carries version_id for atomic publish & rollback.

CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME};

-- 1. Atomic data versions
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.data_versions (
    version_id              UUID PRIMARY KEY,
    version_number          INT UNIQUE NOT NULL,
    cutoff_date_miladi      DATE NOT NULL,
    cutoff_date_jalali      VARCHAR(10) NOT NULL,
    default_euro_rate_ktmn  NUMERIC(12,3) NOT NULL,
    adjustment_factor       NUMERIC(8,4) NOT NULL DEFAULT 1.0000,
    publish_state           VARCHAR(20) NOT NULL CHECK (
        publish_state IN ('STAGING', 'VALIDATED', 'PBIRS_REFRESHING', 'PUBLISHED', 'FAILED', 'ROLLED_BACK')
    ),
    validation_errors_json  JSONB NOT NULL DEFAULT '[]'::jsonb,
    published_by            UUID NOT NULL,
    published_at            TIMESTAMPTZ NULL
);

-- 2. Engineering calendar (Saturday-anchored weekly buckets matching PBIX DATES)
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.dim_calendar (
    date_miladi          DATE PRIMARY KEY,
    date_jalali          VARCHAR(10) NOT NULL,
    week_saturday_date   DATE NOT NULL,
    week_saturday_jalali VARCHAR(10) NOT NULL,
    jalali_year_month    VARCHAR(7) NOT NULL
);

-- 3. BIM elements & CATxx coding
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.bim_elements (
    version_id          UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT '4D_PLANNING',
    discipline_group    VARCHAR(40) NOT NULL,
    revit_element_id    VARCHAR(64) NOT NULL,
    speckle_object_id   VARCHAR(128) NULL,
    model_info_ref      TEXT NULL,
    element_type_name   VARCHAR(200) NULL,
    cat01_system        VARCHAR(120) NULL,
    cat03_micro_loc     VARCHAR(150) NULL,
    cat04_work_package  VARCHAR(150) NULL,
    cat05_size          VARCHAR(100) NULL,
    cat06_unit          VARCHAR(40) NOT NULL,
    cat09_design_qty    NUMERIC(18,4) NOT NULL DEFAULT 0,
    cat12_base_cost_rls NUMERIC(20,2) NOT NULL DEFAULT 0,
    cat13_name          VARCHAR(250) NULL,
    mapping_is_valid    BOOLEAN NOT NULL DEFAULT TRUE,
    PRIMARY KEY (version_id, revit_element_id)
);

-- 4. Schedule activities (extracted directly from .mpp via MPXJ)
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.schedule_activities (
    version_id              UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain             VARCHAR(30) NOT NULL DEFAULT '4D_PLANNING',
    activity_uid            VARCHAR(64) NOT NULL,
    wbs_code                VARCHAR(120) NOT NULL,
    task_name               TEXT NOT NULL,
    system_category_fa      VARCHAR(120) NULL,
    calendar_name           VARCHAR(100) NULL,
    baseline_start          DATE NULL,
    baseline_finish         DATE NULL,
    planned_start           DATE NOT NULL,
    planned_finish          DATE NOT NULL,
    actual_start            DATE NULL,
    actual_finish           DATE NULL,
    weight_factor_pv        NUMERIC(10,6) NOT NULL DEFAULT 0,
    planned_pct_at_cutoff   NUMERIC(6,2) NOT NULL DEFAULT 0,
    actual_pct_at_cutoff    NUMERIC(6,2) NOT NULL DEFAULT 0,
    total_float_days        NUMERIC(8,2) NULL,
    is_critical_verified    BOOLEAN NOT NULL DEFAULT FALSE,
    predecessors_json       JSONB NOT NULL DEFAULT '[]'::jsonb,
    PRIMARY KEY (version_id, activity_uid)
);

-- 5. M:N BIM 4D Links (Activity <-> BIM Element)
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.bim_4d_links (
    version_id          UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT '4D_PLANNING',
    activity_uid        VARCHAR(64) NOT NULL,
    revit_element_id    VARCHAR(64) NOT NULL,
    allocation_ratio    NUMERIC(7,4) NOT NULL DEFAULT 1.0000 CHECK (allocation_ratio > 0 AND allocation_ratio <= 1),
    link_verified       BOOLEAN NOT NULL DEFAULT TRUE,
    PRIMARY KEY (version_id, activity_uid, revit_element_id),
    FOREIGN KEY (version_id, activity_uid) REFERENCES {SCHEMA_NAME}.schedule_activities(version_id, activity_uid),
    FOREIGN KEY (version_id, revit_element_id) REFERENCES {SCHEMA_NAME}.bim_elements(version_id, revit_element_id)
);

-- 6a. Activity-level daily PV/EV weights (no COALESCE in PK)
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.task_daily_weights (
    version_id          UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT '4D_PLANNING',
    date_miladi         DATE NOT NULL REFERENCES {SCHEMA_NAME}.dim_calendar(date_miladi),
    activity_uid        VARCHAR(64) NOT NULL,
    daily_weight_pv     NUMERIC(12,8) NOT NULL DEFAULT 0,
    daily_weight_ev     NUMERIC(12,8) NOT NULL DEFAULT 0,
    PRIMARY KEY (version_id, date_miladi, activity_uid),
    FOREIGN KEY (version_id, activity_uid) REFERENCES {SCHEMA_NAME}.schedule_activities(version_id, activity_uid)
);

-- 6b. Element-level daily cashflow (matching ElementDailyCashFlow & CASH FLOW-STR)
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.element_daily_cashflow (
    version_id              UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain             VARCHAR(30) NOT NULL DEFAULT '5D_COST',
    date_miladi             DATE NOT NULL REFERENCES {SCHEMA_NAME}.dim_calendar(date_miladi),
    revit_element_id        VARCHAR(64) NOT NULL,
    periodic_cashflow_mrls  NUMERIC(18,4) NOT NULL DEFAULT 0,
    PRIMARY KEY (version_id, date_miladi, revit_element_id),
    FOREIGN KEY (version_id, revit_element_id) REFERENCES {SCHEMA_NAME}.bim_elements(version_id, revit_element_id)
);

-- 7. 5-layer BIM 5D cost ledger
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.bim_5d_cost_ledger (
    version_id              UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain             VARCHAR(30) NOT NULL DEFAULT '5D_COST',
    boq_row_code            VARCHAR(80) NOT NULL,
    wbs_code                VARCHAR(120) NULL,
    cat04_work_package      VARCHAR(150) NULL,
    item_description_fa     TEXT NOT NULL,
    unit_name               VARCHAR(40) NOT NULL,
    qty_1_model_bim         NUMERIC(18,4) NOT NULL DEFAULT 0,
    qty_2_contractual       NUMERIC(18,4) NOT NULL DEFAULT 0,
    qty_3_site_recorded     NUMERIC(18,4) NOT NULL DEFAULT 0,
    qty_4_consultant_appr   NUMERIC(18,4) NOT NULL DEFAULT 0,
    qty_5_paid_settled      NUMERIC(18,4) NOT NULL DEFAULT 0,
    unit_rate_rls           NUMERIC(20,2) NOT NULL DEFAULT 0,
    approved_amount_mrls    NUMERIC(20,4) NOT NULL DEFAULT 0,
    paid_amount_mrls        NUMERIC(20,4) NOT NULL DEFAULT 0,
    payment_status_fa       VARCHAR(60) NOT NULL,
    source_file_sheet_row   VARCHAR(250) NOT NULL,
    PRIMARY KEY (version_id, boq_row_code)
);

-- 8. Procurement items
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.procurement_items (
    version_id              UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain             VARCHAR(30) NOT NULL DEFAULT 'PROCUREMENT',
    procurement_item_id     VARCHAR(64) NOT NULL,
    item_title_fa           VARCHAR(250) NOT NULL,
    technical_spec_summary  TEXT NULL,
    unit_name               VARCHAR(40) NULL,
    required_qty            NUMERIC(18,4) NULL,
    delivered_qty           NUMERIC(18,4) NOT NULL DEFAULT 0,
    required_on_site_date   DATE NULL,
    is_overdue_at_cutoff    BOOLEAN NOT NULL DEFAULT FALSE,
    missing_pr_fields       TEXT[] NOT NULL DEFAULT '{}',
    source_reference        VARCHAR(250) NOT NULL,
    PRIMARY KEY (version_id, procurement_item_id)
);

-- 9a. Content-addressed document blobs & chunks (incremental OCR/embedding)
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.document_blobs (
    doc_blob_id         UUID PRIMARY KEY,
    sha256_hash         CHAR(64) UNIQUE NOT NULL,
    file_size_bytes     BIGINT NOT NULL,
    page_count          INT NOT NULL DEFAULT 0,
    ocr_engine          VARCHAR(40) NULL,
    ocr_avg_confidence  NUMERIC(5,2) NULL,
    unreadable_pages    INT[] NOT NULL DEFAULT '{}',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.document_chunks (
    chunk_id                UUID PRIMARY KEY,
    doc_blob_id             UUID NOT NULL REFERENCES {SCHEMA_NAME}.document_blobs(doc_blob_id) ON DELETE CASCADE,
    page_number             INT NOT NULL,
    clause_or_section_ref   VARCHAR(120) NULL,
    chunk_text_clean        TEXT NOT NULL,
    tsv_persian             TSVECTOR,
    embedding_vec           VECTOR(768) NULL
);

CREATE INDEX IF NOT EXISTS idx_{SCHEMA_NAME}_chunks_fts
    ON {SCHEMA_NAME}.document_chunks USING GIN (tsv_persian);
CREATE INDEX IF NOT EXISTS idx_{SCHEMA_NAME}_chunks_vec
    ON {SCHEMA_NAME}.document_chunks USING HNSW (embedding_vec vector_cosine_ops);

-- 9b. Version-scoped document mapping & conflict flags
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.version_documents (
    version_doc_id        UUID PRIMARY KEY,
    version_id            UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    doc_blob_id           UUID NOT NULL REFERENCES {SCHEMA_NAME}.document_blobs(doc_blob_id),
    data_domain           VARCHAR(30) NOT NULL DEFAULT 'CONTRACTS_DOCS',
    doc_canonical_key     VARCHAR(160) NOT NULL,
    file_name             VARCHAR(255) NOT NULL,
    doc_version_label     VARCHAR(50) NULL,
    letter_or_clause_no   VARCHAR(100) NULL,
    doc_date_jalali       VARCHAR(10) NULL,
    has_version_conflict  BOOLEAN NOT NULL DEFAULT FALSE,
    conflict_summary_fa   TEXT NULL,
    is_deleted_in_version BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (version_id, file_name)
);

-- 10. Explicit M:N crosswalk tables (prevent fan-out joins & false causality)
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.procurement_activity_links (
    version_id          UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT 'PROCUREMENT',
    procurement_item_id VARCHAR(64) NOT NULL,
    activity_uid        VARCHAR(64) NOT NULL,
    impact_note_fa      TEXT NULL,
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    mapping_source      VARCHAR(200) NOT NULL,
    PRIMARY KEY (version_id, procurement_item_id, activity_uid),
    FOREIGN KEY (version_id, procurement_item_id) REFERENCES {SCHEMA_NAME}.procurement_items(version_id, procurement_item_id),
    FOREIGN KEY (version_id, activity_uid) REFERENCES {SCHEMA_NAME}.schedule_activities(version_id, activity_uid)
);

CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.procurement_evidence_links (
    version_id          UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT 'PROCUREMENT',
    procurement_item_id VARCHAR(64) NOT NULL,
    version_doc_id      UUID NOT NULL REFERENCES {SCHEMA_NAME}.version_documents(version_doc_id),
    page_number         INT NOT NULL,
    clause_ref          VARCHAR(120) NULL,
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (version_id, procurement_item_id, version_doc_id),
    FOREIGN KEY (version_id, procurement_item_id) REFERENCES {SCHEMA_NAME}.procurement_items(version_id, procurement_item_id)
);

CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.activity_boq_links (
    version_id          UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    data_domain         VARCHAR(30) NOT NULL DEFAULT '5D_COST',
    activity_uid        VARCHAR(64) NOT NULL,
    boq_row_code        VARCHAR(80) NOT NULL,
    allocation_ratio    NUMERIC(7,4) NOT NULL DEFAULT 1.0000 CHECK (allocation_ratio > 0 AND allocation_ratio <= 1),
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    mapping_source      VARCHAR(200) NOT NULL,
    PRIMARY KEY (version_id, activity_uid, boq_row_code),
    FOREIGN KEY (version_id, activity_uid) REFERENCES {SCHEMA_NAME}.schedule_activities(version_id, activity_uid),
    FOREIGN KEY (version_id, boq_row_code) REFERENCES {SCHEMA_NAME}.bim_5d_cost_ledger(version_id, boq_row_code)
);

-- 11. Zero-token saved artifacts
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.saved_artifacts (
    artifact_id             UUID PRIMARY KEY,
    version_id              UUID NOT NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    created_by              UUID NOT NULL,
    data_domain             VARCHAR(30) NOT NULL,
    artifact_type           VARCHAR(30) NOT NULL CHECK (
        artifact_type IN ('CHART_BUNDLE', 'EXCEL_EXPORT', 'PURCHASE_REQ_DRAFT', 'LETTER_DRAFT')
    ),
    title_fa                VARCHAR(250) NOT NULL,
    applied_filters_json    JSONB NOT NULL,
    source_citations_json   JSONB NOT NULL,
    echarts_spec_json       JSONB NULL,
    png_jailed_path         TEXT NULL,
    xlsx_jailed_path        TEXT NULL,
    editable_markdown_body  TEXT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 12. Isolated chat history
CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.chat_sessions (
    session_id  UUID PRIMARY KEY,
    user_id     UUID NOT NULL,
    title_fa    VARCHAR(200) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS {SCHEMA_NAME}.chat_messages (
    message_id              UUID PRIMARY KEY,
    session_id              UUID NOT NULL REFERENCES {SCHEMA_NAME}.chat_sessions(session_id) ON DELETE CASCADE,
    version_id              UUID NULL REFERENCES {SCHEMA_NAME}.data_versions(version_id),
    role                    VARCHAR(20) NOT NULL CHECK (role IN ('USER', 'ASSISTANT', 'SYSTEM')),
    content_structured_json JSONB NOT NULL,
    receipt_id              UUID NULL,
    artifact_ids            UUID[] NOT NULL DEFAULT '{}',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
