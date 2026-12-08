"""
FastAPI Application Entrypoint (T1.4 - T7.6)
"""
from __future__ import annotations

from fastapi import FastAPI
from backend.app.core.logging_redact import install_redacting_filter
from backend.app.analytics.router import router as analytics_router
from backend.app.edge_auth.router import router as edge_auth_router
from backend.app.finops.provider_admin_router import router as provider_admin_router
from backend.app.finops.router import router as finops_router
from backend.app.iam.admin_router import router as admin_iam_router
from backend.app.iam.auth_router import router as auth_router
from backend.app.ingestion.router import router as ingestion_router
from backend.app.llm.chat_router import router as chat_router
from backend.app.llm.draft_service import router as drafts_router
from backend.app.ops.router import router as ops_router
from backend.app.projects.workspace_switch import router as workspace_router

install_redacting_filter()

app = FastAPI(
    title="BIM 4D/5D & Document AI Portal API",
    version="4.0.0",
)

app.include_router(auth_router)
app.include_router(admin_iam_router)
app.include_router(workspace_router)
app.include_router(ingestion_router)
app.include_router(analytics_router)
app.include_router(chat_router)
app.include_router(drafts_router)
app.include_router(provider_admin_router)
app.include_router(finops_router)
app.include_router(ops_router)
app.include_router(edge_auth_router)


@app.get("/api/v1/health")
def health():
    return {"status": "healthy", "version": "4.0.0"}
