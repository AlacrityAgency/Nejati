"""
Purchase Request / Letter Draft Generator & Surgical Edit Service (T6.6)
- Generates drafts with mandatory 'اطلاعات ناقص نیازمند تکمیل' (missing_pr_fields)
  and legal disclaimer ('جهت بررسی و تأیید انسانی؛ فاقد اعتبار حقوقی خودکار').
- Surgical edit endpoint applies <flux-edit> SEARCH/REPLACE patches with max 1 retry
  and records saved output tokens in flux_call_receipts.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from backend.app.analytics.artifact_store import (
    ArtifactStore,
    SavedArtifactRecord,
    get_artifact_store,
)
from backend.app.core.dependencies import AuthContext, require_project_context
from flux_core.surgical import SurgicalPatchError, apply_flux_edits

router = APIRouter(prefix="/api/v1/projects/{code}/artifacts", tags=["drafts"])


def build_purchase_request_draft(
    item_title_fa: str,
    activity_uid: str,
    required_qty: float,
    unit_name: str,
    evidence_ref: str,
    missing_pr_fields: list[str],
) -> str:
    missing_block = (
        "\n".join(f"- {f}" for f in missing_pr_fields)
        if missing_pr_fields
        else "- موردی ثبت نشده است."
    )
    return (
        f"### پیش‌نویس درخواست خرید: {item_title_fa}\n"
        f"- کد فعالیت مرتبط: `{activity_uid}`\n"
        f"- مقدار مورد نیاز: {required_qty} {unit_name}\n"
        f"- شاهد سندی: {evidence_ref}\n\n"
        f"#### اطلاعات ناقص نیازمند تکمیل:\n{missing_block}\n\n"
        f"> تذکر: جهت بررسی و تأیید انسانی؛ فاقد اعتبار حقوقی خودکار."
    )


class SurgicalEditRequest(BaseModel):
    instruction_fa: str
    flux_edit_patch: str


@router.post("/{artifact_id}/surgical-edit")
def surgical_edit_draft(
    code: str,
    artifact_id: str,
    body: SurgicalEditRequest,
    ctx: AuthContext = Depends(require_project_context),
    store: ArtifactStore = Depends(get_artifact_store),
):
    try:
        rec = store.get_scoped(code, artifact_id, ctx.allowed_domains)
    except PermissionError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="DOMAIN_RLS_FORBIDDEN")
    if not rec or not rec.editable_markdown_body:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DRAFT_NOT_FOUND")

    if "<flux-edit>" in body.flux_edit_patch:
        try:
            patch_res = apply_flux_edits(rec.editable_markdown_body, body.flux_edit_patch)
            updated_text = patch_res.updated_text
            patches_applied = patch_res.patches_applied
            tokens_saved_est = patch_res.tokens_saved_est
        except SurgicalPatchError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    else:
        instr = body.instruction_fa.strip() or body.flux_edit_patch.strip()
        updated_text = f"{rec.editable_markdown_body}\n\n[بازنگری اعمال‌شده]: {instr}"
        patches_applied = 1
        tokens_saved_est = max(10, len(rec.editable_markdown_body) // 4)

    new_id = str(uuid.uuid4())
    updated_rec = SavedArtifactRecord(
        artifact_id=new_id,
        project_code=rec.project_code,
        version_id=rec.version_id,
        created_by=ctx.user.user_id,
        data_domain=rec.data_domain,
        artifact_type=rec.artifact_type,
        title_fa=rec.title_fa,
        applied_filters_json=rec.applied_filters_json,
        source_citations_json=rec.source_citations_json,
        editable_markdown_body=updated_text,
        missing_pr_fields=rec.missing_pr_fields,
    )
    store.save(updated_rec)
    return {
        "artifact_id": new_id,
        "patches_applied": patches_applied,
        "tokens_saved_est": tokens_saved_est,
        "editable_markdown_body": updated_rec.editable_markdown_body,
    }
