"""GitHub connector stubs (fixture-backed).

No tokens. No outbound HTTP. When you are ready to go live, replace the body of
each function with calls to the GitHub REST/GraphQL API or an SDK, and load
credentials from the environment / Key Vault — never from this repo.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def search_code(query: str, max_hits: int = 20) -> dict[str, Any]:
    """Stub: return fixture code-search hits. Ignores query filtering beyond echo."""
    data = json.loads((FIXTURES / "github_search.json").read_text(encoding="utf-8"))
    items = data.get("items", [])[:max_hits]
    return {"query": query, "mode": "stub", "items": items}


def get_file(repo: str, path: str, ref: str = "main") -> dict[str, Any]:
    """Stub: return fixture file contents. Echoes repo/path/ref for realism."""
    text = (FIXTURES / "github_file.md").read_text(encoding="utf-8")
    return {
        "mode": "stub",
        "repo": repo,
        "path": path,
        "ref": ref,
        "content": text,
    }


def list_prs(repo: str, state: str = "all", max_items: int = 20) -> dict[str, Any]:
    """Stub: return fixture pull requests."""
    data = json.loads((FIXTURES / "github_prs.json").read_text(encoding="utf-8"))
    prs = data.get("pull_requests", [])
    if state != "all":
        prs = [p for p in prs if p.get("state") == state]
    return {"mode": "stub", "repo": repo, "pull_requests": prs[:max_items]}
