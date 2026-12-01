"""Caller identity, role checks, and scoped/restricted clearance.

Layers (coarsest to finest):
1. Entra app roles — which tools a caller can see/call
2. Scope membership — which project/engagement IDs they may access
3. Restricted wall — facts/docs tagged restricted need an extra role + scope clearance

Dev mode (MCP_AUTH=none) reads scopes from MCP_DEV_SCOPES (comma-separated).
Production should replace scopes_for() with your company's ACL source.
"""

from __future__ import annotations

import os
from typing import Any, Iterable

# Entra app roles (create these on the app registration; assign via security groups).
ROLE_USER = "MCP.User"
ROLE_KNOWLEDGE = "MCP.Knowledge.Read"
ROLE_CONNECTORS = "MCP.Connectors.Read"
ROLE_MEMORY_ADMIN = "MCP.Memory.Admin"
ROLE_SCOPE_SENSITIVE = "MCP.Scope.Sensitive"

# Fixed strings so the call log can classify denials with a simple compare.
ACCESS_DENIED_MEMORY = "Access denied for this memory."
ACCESS_DENIED_SCOPE = "Access denied for this scope."

# Tool -> role required to see and call it. Missing entry = refused (fail closed).
TOOL_ROLES: dict[str, str] = {
    "whoami": ROLE_USER,
    "kb_list": ROLE_KNOWLEDGE,
    "kb_search": ROLE_KNOWLEDGE,
    "kb_read": ROLE_KNOWLEDGE,
    "memory_get": ROLE_USER,
    "github_search_code": ROLE_CONNECTORS,
    "github_get_file": ROLE_CONNECTORS,
    "github_list_prs": ROLE_CONNECTORS,
    "slack_search_messages": ROLE_CONNECTORS,
    "slack_read_channel": ROLE_CONNECTORS,
}


def allowed_tool(tool: str, roles: Iterable[str]) -> bool:
    required = TOOL_ROLES.get(tool)
    return required is not None and required in set(roles)


def scopes_for(who: dict[str, Any]) -> set[str]:
    """Scope IDs the caller may access.

    Dev: MCP_DEV_SCOPES=proj-alpha,proj-beta
    Prod: replace this function to call your ACL system using who['oid'].
    """
    raw = os.environ.get("MCP_DEV_SCOPES", "proj-alpha")
    return {s.strip() for s in raw.split(",") if s.strip()}


def can_see_fact(who: dict[str, Any], sensitivity: str, scope_ids: list[str]) -> bool:
    """Whether this caller may be served a memory fact."""
    roles = set(who.get("roles") or [])
    cleared = scopes_for(who)

    if sensitivity == "public_internal":
        return ROLE_USER in roles or ROLE_KNOWLEDGE in roles

    if sensitivity == "scoped":
        if not scope_ids:
            return False
        return bool(cleared.intersection(scope_ids))

    if sensitivity == "restricted":
        if ROLE_SCOPE_SENSITIVE not in roles:
            return False
        if not scope_ids:
            return False
        return bool(cleared.intersection(scope_ids))

    return False
