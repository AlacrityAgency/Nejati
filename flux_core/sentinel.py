"""
Flux ContextSentinel (T5.1)
Maintains compact, immutable project invariants (project_code, version_id,
cutoff_date, active_role, allowed_domains) in the prompt header.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ContextSentinel:
    project_code: str
    version_id: str
    cutoff_date_jalali: str
    default_euro_rate_ktmn: float
    allowed_domains: tuple[str, ...]

    def render_header(self) -> str:
        domains = ",".join(self.allowed_domains)
        return (
            f"[INVARIANT] project={self.project_code} | version={self.version_id} "
            f"| cutoff={self.cutoff_date_jalali} | euro_ktmn={self.default_euro_rate_ktmn} "
            f"| domains={domains} | rule=NO_LLM_MATH_ONLY_SQL_TOOLS"
        )
