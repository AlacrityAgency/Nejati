-- T1.2: Semantic Views & Shared Functions for {SCHEMA_NAME}
-- Guarantees 100% numeric parity between Power BI Report Server and AI Assistant.

CREATE OR REPLACE FUNCTION {SCHEMA_NAME}.fn_cashflow_str_summary(
    p_version_id        UUID,
    p_euro_rate_ktmn    NUMERIC DEFAULT NULL,
    p_discipline_group  VARCHAR DEFAULT 'STR',
    p_start_date        DATE DEFAULT NULL,
    p_end_date          DATE DEFAULT NULL,
    p_cat03_micro_loc   VARCHAR DEFAULT NULL,
    p_cat04_work_pkg    VARCHAR DEFAULT NULL
)
RETURNS TABLE (
    week_saturday_miladi         DATE,
    week_saturday_jalali         VARCHAR,
    periodic_cashflow_adj_mrls   NUMERIC,
    cumulative_cashflow_adj_mrls NUMERIC,
    periodic_cost_dynamic_eur    NUMERIC
) LANGUAGE sql STABLE AS $$
    WITH params AS (
        SELECT
            v.version_id,
            v.adjustment_factor,
            COALESCE(p_euro_rate_ktmn, v.default_euro_rate_ktmn) AS euro_rate_ktmn
        FROM {SCHEMA_NAME}.data_versions v
        WHERE v.version_id = p_version_id
    ),
    weekly AS (
        SELECT
            c.week_saturday_date,
            c.week_saturday_jalali,
            ROUND(SUM(d.periodic_cashflow_mrls * p.adjustment_factor), 2) AS periodic_adj_mrls,
            -- 1 MRLS = 100k Toman; dividing by Euro rate in kToman multiplies by 100.0
            ROUND(SUM((d.periodic_cashflow_mrls * p.adjustment_factor * 100.0) / NULLIF(p.euro_rate_ktmn, 0)), 2) AS periodic_eur
        FROM {SCHEMA_NAME}.element_daily_cashflow d
        JOIN {SCHEMA_NAME}.bim_elements e
          ON e.version_id = d.version_id AND e.revit_element_id = d.revit_element_id
        JOIN {SCHEMA_NAME}.dim_calendar c
          ON c.date_miladi = d.date_miladi
        CROSS JOIN params p
        WHERE d.version_id = p.version_id
          AND (p_discipline_group IS NULL OR e.discipline_group = p_discipline_group)
          AND (p_start_date IS NULL OR d.date_miladi >= p_start_date)
          AND (p_end_date IS NULL OR d.date_miladi <= p_end_date)
          AND (p_cat03_micro_loc IS NULL OR e.cat03_micro_loc = p_cat03_micro_loc)
          AND (p_cat04_work_pkg IS NULL OR e.cat04_work_package = p_cat04_work_pkg)
        GROUP BY c.week_saturday_date, c.week_saturday_jalali
    )
    SELECT
        week_saturday_date,
        week_saturday_jalali,
        periodic_adj_mrls,
        SUM(periodic_adj_mrls) OVER (ORDER BY week_saturday_date),
        periodic_eur
    FROM weekly
    ORDER BY week_saturday_date;
$$;

-- Semantic View 1: 4D Delayed Activities
CREATE OR REPLACE VIEW {SCHEMA_NAME}.v_4d_delayed_activities AS
SELECT
    a.version_id,
    a.data_domain,
    a.activity_uid,
    a.wbs_code,
    a.task_name,
    a.system_category_fa,
    a.planned_start,
    a.planned_finish,
    a.actual_start,
    a.actual_finish,
    a.planned_pct_at_cutoff,
    a.actual_pct_at_cutoff,
    ROUND(a.planned_pct_at_cutoff - a.actual_pct_at_cutoff, 2) AS variance_pct,
    a.total_float_days,
    a.is_critical_verified
FROM {SCHEMA_NAME}.schedule_activities a
WHERE a.actual_pct_at_cutoff < a.planned_pct_at_cutoff;

-- Semantic View 2: 5D Cost Summary (5-layer quantities & financials)
CREATE OR REPLACE VIEW {SCHEMA_NAME}.v_5d_cost_summary AS
SELECT
    l.version_id,
    l.data_domain,
    l.boq_row_code,
    l.wbs_code,
    l.cat04_work_package,
    l.item_description_fa,
    l.unit_name,
    l.qty_1_model_bim,
    l.qty_2_contractual,
    l.qty_3_site_recorded,
    l.qty_4_consultant_appr,
    l.qty_5_paid_settled,
    l.unit_rate_rls,
    l.approved_amount_mrls,
    l.paid_amount_mrls,
    (l.approved_amount_mrls - l.paid_amount_mrls) AS unpaid_approved_mrls,
    l.payment_status_fa,
    l.source_file_sheet_row
FROM {SCHEMA_NAME}.bim_5d_cost_ledger l;

-- Semantic View 3: Overdue Procurement Acceptance Chain
CREATE OR REPLACE VIEW {SCHEMA_NAME}.v_procurement_overdue_chain AS
SELECT
    p.version_id,
    p.data_domain,
    p.procurement_item_id,
    p.item_title_fa,
    p.unit_name,
    p.required_qty,
    p.delivered_qty,
    p.required_on_site_date,
    p.is_overdue_at_cutoff,
    p.missing_pr_fields,
    pal.activity_uid,
    sa.task_name AS linked_task_name,
    COALESCE(pal.is_verified, FALSE) AS activity_link_verified,
    pel.version_doc_id,
    vd.file_name AS evidence_file_name,
    pel.page_number AS evidence_page,
    pel.clause_ref AS evidence_clause,
    COALESCE(pel.is_verified, FALSE) AS evidence_link_verified
FROM {SCHEMA_NAME}.procurement_items p
LEFT JOIN {SCHEMA_NAME}.procurement_activity_links pal
  ON pal.version_id = p.version_id AND pal.procurement_item_id = p.procurement_item_id
LEFT JOIN {SCHEMA_NAME}.schedule_activities sa
  ON sa.version_id = pal.version_id AND sa.activity_uid = pal.activity_uid
LEFT JOIN {SCHEMA_NAME}.procurement_evidence_links pel
  ON pel.version_id = p.version_id AND pel.procurement_item_id = p.procurement_item_id
LEFT JOIN {SCHEMA_NAME}.version_documents vd
  ON vd.version_doc_id = pel.version_doc_id;
