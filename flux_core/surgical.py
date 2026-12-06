"""
Flux Surgical Patch Engine (<flux-edit> SEARCH/REPLACE) (T5.1, T6.6)
Applies minimal targeted edits to existing drafts without regenerating the entire document.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

FLUX_EDIT_BLOCK_RE = re.compile(
    r"<flux-edit>\s*<<<<<<< SEARCH\n(.*?)\n=======\n(.*?)\n>>>>>>> REPLACE\s*</flux-edit>",
    re.DOTALL,
)


class SurgicalPatchError(ValueError):
    pass


@dataclass
class PatchResult:
    updated_text: str
    patches_applied: int
    tokens_saved_est: int


def apply_flux_edits(original_text: str, patch_payload: str) -> PatchResult:
    matches = FLUX_EDIT_BLOCK_RE.findall(patch_payload)
    if not matches:
        raise SurgicalPatchError("NO_VALID_FLUX_EDIT_BLOCK_FOUND")

    current = original_text
    for search_block, replace_block in matches:
        count = current.count(search_block)
        if count == 0:
            raise SurgicalPatchError("SEARCH_BLOCK_NOT_FOUND")
        if count > 1:
            raise SurgicalPatchError("SEARCH_BLOCK_AMBIGUOUS_MULTIPLE_MATCHES")
        current = current.replace(search_block, replace_block, 1)

    saved_chars = max(0, len(current) - len(patch_payload))
    return PatchResult(
        updated_text=current,
        patches_applied=len(matches),
        tokens_saved_est=max(0, saved_chars // 3),
    )
