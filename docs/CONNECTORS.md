# Connectors: one server vs many MCPs

## The choice

| Approach | Pros | Cons |
|---|---|---|
| **Vendor / separate MCP per product** | Fast to try; upstream maintains the API | Separate auth and audit; harder shared policy; noisy tool lists |
| **Unified server (this kit)** | One Entra app, one log, one clearance model, one instruction block | You own the connector code and upgrades |

Use separate MCPs to explore. Move tools you rely on (or that touch regulated data) into the unified server when shared controls matter.

## What ships here

Stub modules under `server/connectors/`:

| Module | Tools | Behavior |
|---|---|---|
| `github.py` | `github_search_code`, `github_get_file`, `github_list_prs` | Read JSON/md fixtures; `mode: "stub"` |
| `slack.py` | `slack_search_messages`, `slack_read_channel` | Same |

No tokens. No HTTP. Safe to share the folder.

## Wiring a real client later

1. Keep the **tool names and docstrings** stable so Claude's habits do not break.
2. Load credentials from the environment / Key Vault only (never commit them; do not add real values to `.env.example`).
3. Replace the body of each stub function with SDK or REST calls.
4. Enforce the same caps you use elsewhere: timeouts, max rows/chars, no secrets in responses.
5. Apply scope/restricted checks if the upstream system does not already enforce them for the caller's identity.
6. Prefer **read-only** scopes on GitHub App / Slack bot tokens until you have a clear write use case.
7. Extend tests: fixture mode still works when tokens are absent; live mode is optional and CI-gated.

Example shape (do not paste secrets):

```python
# Inside github.search_code — after you decide to go live
# token = os.environ["GITHUB_TOKEN"]  # from Key Vault in prod
# return live_search(token, query, max_hits)
return fixture_search(query, max_hits)  # default in this kit
```

## Adding a new connector family

1. Create `server/connectors/<name>.py` + fixtures.
2. Register `@mcp.tool` functions in `server.py` with clear AI-facing docstrings.
3. Add each tool to `access.TOOL_ROLES` (usually `MCP.Connectors.Read` or a tighter role).
4. Document the family in this file and in `DESIGN.md` if it changes the architecture.
5. Add offline tests that assert fixture shape and role gating.

## When not to unify

- The vendor MCP is the system of record and already meets your compliance bar.
- The API is experimental and changes weekly — keep it separate until it stabilizes.
- Write actions that need a dedicated approval UX outside Claude.
