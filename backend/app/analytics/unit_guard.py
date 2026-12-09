"""
Engineering Unit & Cutoff Date Guard (T6.2)
- Normalizes Persian unit synonyms (متر مکعب / مترمکعب / m3, تن / ton, کیلوگرم / kg).
- Blocks numeric summation/charting across heterogeneous physical units unless
  converted to monetary (Rials/Euro) basis.
- Flags cutoff_date mismatch against the active version.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

UNIT_SYNONYMS: dict[str, str] = {
    "متر مکعب": "m3",
    "مترمکعب": "m3",
    "m3": "m3",
    "m³": "m3",
    "تن": "ton",
    "ton": "ton",
    "کیلوگرم": "kg",
    "kg": "kg",
    "متر مربع": "m2",
    "مترمربع": "m2",
    "m2": "m2",
    "m²": "m2",
    "متر طول": "m",
    "متر": "m",
    "m": "m",
    "عدد": "pcs",
    "دستگاه": "pcs",
    "ریال": "rls",
    "میلیون ریال": "mrls",
    "یورو": "eur",
}


class HeterogeneousUnitError(ValueError):
    code = "HETEROGENEOUS_UNITS_CANNOT_SUM"


@dataclass(frozen=True)
class UnitGuardResult:
    is_homogeneous: bool
    canonical_units: tuple[str, ...]
    cutoff_warning: str | None = None


def normalize_unit(unit_raw: str) -> str:
    cleaned = " ".join((unit_raw or "").strip().lower().split())
    return UNIT_SYNONYMS.get(cleaned, cleaned)


def validate_unit_homogeneity(
    rows: Sequence[dict[str, Any]],
    unit_key: str = "unit_name",
    allow_monetary_fallback: bool = False,
    requested_cutoff: str | None = None,
    active_cutoff: str | None = None,
) -> UnitGuardResult:
    canonical = tuple(sorted({normalize_unit(str(r.get(unit_key, ""))) for r in rows if r.get(unit_key)}))
    cutoff_warn = None
    if requested_cutoff and active_cutoff and requested_cutoff != active_cutoff:
        cutoff_warn = f"هشدار تاریخ برش: تاریخ درخواستی ({requested_cutoff}) با تاریخ برش نسخه جاری ({active_cutoff}) متفاوت است."

    if len(canonical) > 1 and not allow_monetary_fallback:
        raise HeterogeneousUnitError(
            f"جمع عددی واحدهای ناهمگن ({', '.join(canonical)}) مجاز نیست؛ از تفکیک بر اساس واحد یا ارزش ریالی/یورویی استفاده کنید."
        )
    return UnitGuardResult(
        is_homogeneous=len(canonical) <= 1,
        canonical_units=canonical,
        cutoff_warning=cutoff_warn,
    )
