#!/usr/bin/env bash
# Offline tests for the unified MCP server. Needs uv (fetches Python and fastmcp).
set -u
cd "$(dirname "$0")"
echo "== server"
(cd server && uv run --no-project --python 3.12 --with fastmcp==4.1.6 python test_server.py) || {
  echo "== FAILED"
  exit 1
}
echo "== all passed"
