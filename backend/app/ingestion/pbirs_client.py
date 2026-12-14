"""
Power BI Report Server (PBIRS) REST API v2.0 Client (T3.5)
Supports live PBIRS Model.Refresh and controlled MOCK_PBI_MODE with error injection for tests.
"""
from __future__ import annotations

from typing import Any

import httpx

from backend.app.core.config import get_settings


class PbirsRefreshError(RuntimeError):
    pass


class PbirsClient:
    def __init__(
        self,
        base_url: str | None = None,
        mock_mode: bool | None = None,
        auth: Any = None,
        headers: dict[str, str] | None = None,
        username: str | None = None,
        password: str | None = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.pbirs_internal_url).rstrip("/")
        self.mock_mode = settings.mock_pbi_mode if mock_mode is None else mock_mode
        self.inject_failure: bool = False
        self.auth = auth if auth is not None else ((username, password) if username and password is not None else None)
        self.headers = dict(headers) if headers else {}

    def _build_refresh_url(self, report_id_or_path: str) -> str:
        clean_ref = report_id_or_path.split("?", 1)[0]
        if clean_ref.startswith("/"):
            escaped = clean_ref.replace("'", "''")
            odata_key = f"Path='{escaped}'"
        else:
            odata_key = clean_ref
        return f"{self.base_url}/reports/api/v2.0/PowerBIReports({odata_key})/Model.Refresh"

    def trigger_model_refresh(self, report_id_or_path: str) -> dict[str, str]:
        if self.mock_mode:
            if self.inject_failure:
                raise PbirsRefreshError("MOCK_PBIRS_REFRESH_FAILED: Simulated Model.Refresh failure")
            return {"status": "Succeeded", "report": report_id_or_path}

        url = self._build_refresh_url(report_id_or_path)
        with httpx.Client(timeout=30.0, auth=self.auth, headers=self.headers) as client:
            resp = client.post(url)
            if resp.status_code >= 400:
                raise PbirsRefreshError(f"PBIRS Model.Refresh HTTP {resp.status_code}: {resp.text[:200]}")
            return {"status": "Succeeded", "report": report_id_or_path}
