"""
Power BI Report Server (PBIRS) REST API v2.0 Client (T3.5)
Supports live PBIRS Model.Refresh and controlled MOCK_PBI_MODE with error injection for tests.
"""
from __future__ import annotations

import httpx

from backend.app.core.config import get_settings


class PbirsRefreshError(RuntimeError):
    pass


class PbirsClient:
    def __init__(self, base_url: str | None = None, mock_mode: bool | None = None) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.pbirs_internal_url).rstrip("/")
        self.mock_mode = settings.mock_pbi_mode if mock_mode is None else mock_mode
        self.inject_failure: bool = False

    def trigger_model_refresh(self, report_id_or_path: str) -> dict[str, str]:
        if self.mock_mode:
            if self.inject_failure:
                raise PbirsRefreshError("MOCK_PBIRS_REFRESH_FAILED: Simulated Model.Refresh failure")
            return {"status": "Succeeded", "report": report_id_or_path}

        url = f"{self.base_url}/reports/api/v2.0/PowerBIReports({report_id_or_path})/Model.Refresh"
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url)
            if resp.status_code >= 400:
                raise PbirsRefreshError(f"PBIRS Model.Refresh HTTP {resp.status_code}: {resp.text[:200]}")
            return {"status": "Succeeded", "report": report_id_or_path}
