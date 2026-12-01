# Build and run

## Prerequisites

- [`uv`](https://docs.astral.sh/uv/) (downloads Python 3.12 and FastMCP for you)
- Claude Code or another MCP client
- For shared mode: an Entra ID tenant and permission to create an app registration

## Offline tests

From the kit root:

```bash
bash run-tests.sh
```

Or:

```bash
cd server
uv run --no-project --python 3.12 --with fastmcp==4.1.6 python test_server.py
```

## Local (no sign-in)

```bash
cd server
MCP_AUTH=none uv run --no-project --python 3.12 --with fastmcp==4.1.6 python server.py
```

Register with Claude Code (adjust the absolute path):

```bash
claude mcp add --scope user company-mcp -- \
  uv run --no-project --python 3.12 --with fastmcp==4.1.6 \
  python /ABS/PATH/TO/CUSTOM_MCP/server/server.py
```

Ensure the process Claude starts sees `MCP_AUTH=none` (and optionally `MCP_DEV_ROLES`, `MCP_DEV_SCOPES`).

Optional env:

| Variable | Purpose |
|---|---|
| `MCP_DEV_ROLES` | Comma-separated app roles for local callers |
| `MCP_DEV_SCOPES` | Comma-separated scope IDs the local caller is cleared for |
| `MCP_KNOWLEDGE_DIR` | Override knowledge folder |
| `MCP_MEMORY_FILE` | Override memory JSON path |
| `MCP_CALL_LOG` | Override JSONL log path |

## Entra setup (once per environment)

In Entra admin center → **App registrations** → New registration:

1. **Name** e.g. `company-mcp-dev`. **Supported accounts**: this organization only.
2. **Redirect URI**: platform *Web*, `https://<your-server>/auth/callback` (local test: `http://localhost:8000/auth/callback`).
3. **Certificates & secrets** → client secret; store in Key Vault; set an expiry reminder.
4. **Expose an API** → Application ID URI → scope `mcp.access`.
5. **Manifest** → `"requestedAccessTokenVersion": 2`.
6. **App roles** (Users/Groups):
   - `MCP.User`
   - `MCP.Knowledge.Read`
   - `MCP.Connectors.Read`
   - `MCP.Memory.Admin`
   - `MCP.Scope.Sensitive`
7. **Enterprise application** → Assignment required = **Yes**; assign security groups to roles.
8. Conditional Access for the app (MFA, compliant device).
9. Two owners on the registration.

Map new tools in `server/access.py` → `TOOL_ROLES`. Missing entry = refused for everyone.

## Run with Entra (HTTP)

Copy placeholders from `server/.env.example` into your runtime environment (not into git). Then:

```bash
cd server
uv run --no-project --python 3.12 --with fastmcp==4.1.6 python server.py
# listens on :8000, MCP endpoint /mcp
```

Connect Claude Code (flags vary by version — check `claude mcp add --help`):

```bash
claude mcp add --transport http --client-id <id> --client-secret --callback-port 8080 \
  company-mcp https://mcp.example.com/mcp
```

Register `http://localhost:8080/callback` on the app registration when using Claude Code's callback port.

## Verify access

1. Call `whoami` — expect your UPN, roles, and scopes.
2. Call `memory_get` with a public term from your seed facts.
3. Confirm an unassigned user cannot sign in (Assignment required).
4. Confirm a user without `MCP.Connectors.Read` does not see `github_*` / `slack_*`.
