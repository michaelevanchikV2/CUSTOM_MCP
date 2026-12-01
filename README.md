# Company Unified MCP

A portable kit for building **one** MCP server that gives Claude your company's knowledge, verified facts, and connector tools (GitHub, Slack, …) — instead of installing a separate MCP server for each product.

- **Auth:** Microsoft Entra ID for shared HTTP; `MCP_AUTH=none` for local stdio.
- **Connectors:** stubs with fixtures only. No tokens and no outbound API calls in this kit.
- **Access:** layered — Entra roles, then scope membership, then a restricted wall. Single organization (not multi-company tenancy).

**Start with [`DESIGN.md`](DESIGN.md).** Agents: read [`CLAUDE.md`](CLAUDE.md).

| Path | What |
|---|---|
| [`DESIGN.md`](DESIGN.md) | Architecture, security layers, build order |
| [`docs/HOW_MCP_WORKS.md`](docs/HOW_MCP_WORKS.md) | What MCP is and how a call flows |
| [`docs/BUILD_AND_RUN.md`](docs/BUILD_AND_RUN.md) | Run locally, Entra setup, connect Claude |
| [`docs/SECURITY_MODEL.md`](docs/SECURITY_MODEL.md) | Roles, scopes, restricted facts |
| [`docs/CONNECTORS.md`](docs/CONNECTORS.md) | One server vs many; wiring real APIs later |
| [`server/`](server/) | FastMCP implementation + offline tests |
| [`templates/`](templates/) | SQL schema and learning-job prompt (design) |

## Quick start

Needs [`uv`](https://docs.astral.sh/uv/).

```bash
bash run-tests.sh
```

Local (no sign-in), for Claude Code:

```bash
cd server
MCP_AUTH=none uv run --no-project --python 3.12 --with fastmcp==4.1.6 python server.py
```

Register once:

```bash
claude mcp add --scope user company-mcp -- uv run --no-project --python 3.12 --with fastmcp==4.1.6 python /ABS/PATH/TO/CUSTOM_MCP/server/server.py
```

Set `MCP_AUTH=none` in the environment Claude uses to start the process (or export it before `claude`).

Shared Entra HTTP: see [`docs/BUILD_AND_RUN.md`](docs/BUILD_AND_RUN.md).

## Build order

1. Run tests; try `whoami`, `memory_get`, `kb_*`, stub `github_*` / `slack_*` locally.
2. Replace `server/knowledge/` with your own non-secret documents and seed facts.
3. Stand up Entra app registration + `starter` HTTP mode.
4. Point scope membership at your real ACL (`access.scopes_for`).
5. Wire live GitHub/Slack clients (optional); keep secrets in Key Vault.
6. Platform DB (`templates/schema.sql`) and learning job when you outgrow JSON files.
