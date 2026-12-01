# Agent guide: this MCP kit

- Prefer changing `server/` and `docs/` in this folder only. Do not pull company-specific names or secrets from elsewhere into this kit.
- Run tests with `bash run-tests.sh` (needs `uv`). Offline tests must stay green.
- Pin FastMCP at `fastmcp==4.1.6` unless you update tests for a newer major.
- Connectors under `server/connectors/` are **stubs**. Do not add live HTTP clients or tokens here unless the owner explicitly asks.
- New tools must be added to `access.TOOL_ROLES` (fail closed) and covered by a test.
- Memory facts use `organization` (not multi-tenant company codes). Clearance uses `sensitivity` + `scope_ids`.
- Keep documentation industry-neutral.
