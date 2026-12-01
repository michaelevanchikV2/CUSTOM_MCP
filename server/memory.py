"""Business-memory document: schema, loading, clearance-aware retrieval.

One JSON document for the organization. Facts have status and review dates;
only verified (or labelled disputed), unexpired facts that pass clearance are served.
Retrieval is keyword scoring, not an LLM.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

NO_RELEVANT_MEMORY = "No relevant memory."
_WORD = re.compile(r"[a-z0-9]+")
_STOP = {
    "the", "a", "an", "is", "are", "of", "to", "in", "and", "or", "what", "how",
    "does", "do", "mean", "at", "for", "on", "by", "it", "this", "that", "with",
}


class Fact(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,128}$")
    statement: str = Field(min_length=1, max_length=4000)
    category: str
    scope: str  # human-readable domain, e.g. "sales reporting"
    evidence: list[str] = Field(min_length=1, max_length=20)
    status: Literal["proposed", "verified", "disputed", "superseded"]
    memory_type: Literal["fact", "interpretation", "failure_guard"] = "fact"
    sensitivity: Literal["public_internal", "scoped", "restricted"] = "public_internal"
    scope_ids: list[str] = Field(default_factory=list)
    verified_at: date | None = None
    review_after: date | None = None
    verification: str = ""
    valid_from: date | None = None
    valid_to: date | None = None
    supersedes: list[str] = Field(default_factory=list)
    conflicts_with: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def verified_needs_proof(self) -> "Fact":
        if self.status == "verified" and not (self.verified_at and self.review_after and self.verification.strip()):
            raise ValueError(f"{self.id}: verified facts need verified_at, review_after and verification")
        if self.sensitivity in ("scoped", "restricted") and not self.scope_ids:
            raise ValueError(f"{self.id}: {self.sensitivity} facts need at least one scope_id")
        return self


class MemoryDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1]
    organization: str
    updated_at: str
    facts: list[Fact]

    @model_validator(mode="after")
    def unique_ids(self) -> "MemoryDocument":
        ids = [f.id for f in self.facts]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate fact ids")
        known = set(ids)
        for f in self.facts:
            for ref in f.supersedes + f.conflicts_with:
                if ref == f.id or ref not in known:
                    raise ValueError(f"{f.id}: relation to unknown id {ref!r}")
        return self


def load(path: Path) -> MemoryDocument | None:
    if not path.is_file():
        return None
    return MemoryDocument.model_validate(json.loads(path.read_text(encoding="utf-8")))


def servable(doc: MemoryDocument, as_of: date) -> list[Fact]:
    """Verified facts inside their validity window and before review_after, plus in-window disputed facts."""

    def in_window(f: Fact) -> bool:
        return (f.valid_from is None or f.valid_from <= as_of) and (f.valid_to is None or f.valid_to >= as_of)

    out = []
    for f in doc.facts:
        if not in_window(f):
            continue
        if f.status == "verified" and f.review_after and f.review_after >= as_of:
            out.append(f)
        elif f.status == "disputed":
            out.append(f)
    return out


def filter_cleared(facts: list[Fact], who: dict[str, Any], can_see) -> list[Fact]:
    """Keep facts the caller is cleared to see. `can_see(who, sensitivity, scope_ids)`."""
    return [f for f in facts if can_see(who, f.sensitivity, f.scope_ids)]


def _words(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if w not in _STOP and len(w) > 1}


def search(facts: list[Fact], query: str, limit: int = 5) -> list[Fact]:
    wanted = _words(query)
    scored = []
    for f in facts:
        score = len(wanted & _words(f"{f.statement} {f.category} {f.scope}"))
        if score:
            scored.append((score, f))
    scored.sort(key=lambda pair: (-pair[0], pair[1].id))
    return [f for _, f in scored[:limit]]


def render(facts: list[Fact]) -> str:
    if not facts:
        return NO_RELEVANT_MEMORY
    lines = []
    for f in facts:
        prefix = "DISPUTED: " if f.status == "disputed" else ""
        lines.append(f"- {prefix}{f.statement}")
    return "\n".join(lines)
