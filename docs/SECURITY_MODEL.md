# Security model

Single organization. Access is layered so the same server can serve open internal knowledge and tightly held facts without multi-company tenancy.

## Layers

```
Entra sign-in
   → app roles (which tools)
   → scope membership (which projects / engagements)
   → restricted wall (extra role + scope)
```

### 1. App roles

Defined on the Entra app registration; assigned to **groups**, not individuals when possible.

| Role | Intent |
|---|---|
| `MCP.User` | Baseline: `whoami`, `memory_get` |
| `MCP.Knowledge.Read` | `kb_list`, `kb_search`, `kb_read` |
| `MCP.Connectors.Read` | `github_*`, `slack_*` |
| `MCP.Memory.Admin` | Future: approve/verify facts |
| `MCP.Scope.Sensitive` | Required for `restricted` facts |

Fail closed: a tool missing from `TOOL_ROLES` is hidden and refused.

### 2. Scope membership

`scope_id` values are opaque IDs your company already uses (project, engagement, team). In this kit:

- Dev: `MCP_DEV_SCOPES=proj-alpha,proj-beta`
- Prod: replace `access.scopes_for()` to read your ACL (or `mcp.caller_scope` in `templates/schema.sql`)

### 3. Fact sensitivity

| `sensitivity` | Who can see it |
|---|---|
| `public_internal` | Callers with `MCP.User` (or knowledge role) |
| `scoped` | Caller must share at least one `scope_id` with the fact |
| `restricted` | Needs `MCP.Scope.Sensitive` **and** a matching `scope_id` |

`memory_get` searches servable facts, then drops those the caller cannot see. If matches existed but none were cleared → exactly `Access denied for this memory.` If none matched → `No relevant memory.`

## What never goes in knowledge or memory

- Passwords, API tokens, private keys, connection strings
- Government IDs, payment card data, health data, precise personal contact details
- Sealed or restricted work product that should not leave the system of record
- Anything you would not put in a shared internal wiki

Use connectors or systems of record for live sensitive content; put only durable, approved meaning in memory.

## Logging

Every tool call writes a JSON line (or later a SQL row): time, caller oid/UPN, tool, redacted input, status, duration. Memory misses and clearance denials are flagged for the learning job and for access reviews.

Retention and who may read logs are a Compliance decision — pick a number of days and enforce with a delete job.

## Replacing the fixture ACL

1. Keep role gating in middleware.
2. Change `scopes_for(who)` to call your directory / matter / project system using `who["oid"]`.
3. Add tests that a caller without scope B cannot retrieve a `scoped` fact for B.
4. Spot-check `restricted` facts with and without `MCP.Scope.Sensitive`.
