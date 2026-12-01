"""Offline tests: tools, role gating, clearance, stubs (MCP_AUTH=none), then Entra wiring.

    uv run --no-project --python 3.12 --with fastmcp==4.1.6 python test_server.py
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

LOG = Path(tempfile.mkdtemp()) / "calls.jsonl"
fails = 0

ALL_TOOLS = sorted(
    [
        "github_get_file",
        "github_list_prs",
        "github_search_code",
        "kb_list",
        "kb_read",
        "kb_search",
        "memory_get",
        "slack_read_channel",
        "slack_search_messages",
        "whoami",
    ]
)


def expect(label: str, ok: bool, detail: object = "") -> None:
    global fails
    print(("ok   " if ok else "FAIL ") + label + ("" if ok else f": {detail}"))
    fails += 0 if ok else 1


async def dev_mode() -> None:
    os.environ.update(
        MCP_AUTH="none",
        MCP_CALL_LOG=str(LOG),
        MCP_DEV_ROLES="MCP.User,MCP.Knowledge.Read,MCP.Connectors.Read,MCP.Scope.Sensitive",
        MCP_DEV_SCOPES="proj-alpha",
    )
    from fastmcp import Client

    from server import mcp

    async with Client(mcp) as client:
        names = sorted(t.name for t in await client.list_tools())
        expect("user sees all tools", names == ALL_TOOLS, names)

        who = (await client.call_tool("whoami", {})).data
        expect("whoami shows scopes", who.get("scopes") == ["proj-alpha"], who)

        hit = (await client.call_tool("memory_get", {"query": "what counts as an active customer"})).data
        expect("memory_get serves a public fact", "active customer" in hit, hit)

        scoped = (await client.call_tool("memory_get", {"query": "billing view v_alpha_invoices"})).data
        expect("memory_get serves scoped fact when cleared", "proj-alpha" in scoped or "v_alpha_invoices" in scoped, scoped)

        # Query must match only the restricted fixture (shared tokens like "proj" also hit scoped facts).
        denied = (await client.call_tool("memory_get", {"query": "confidential engagement placeholder"})).data
        expect(
            "restricted fact denied without matching scope",
            "Access denied for this memory." in denied,
            denied,
        )

        bad = await client.call_tool("kb_read", {"name": "../server.py"}, raise_on_error=False)
        expect("path escape refused", bad.is_error)

        gh = (await client.call_tool("github_search_code", {"query": "active customer"})).data
        expect("github stub returns fixture", gh.get("mode") == "stub" and gh.get("items"), gh)

        sl = (await client.call_tool("slack_search_messages", {"query": "active customer"})).data
        expect("slack stub returns fixture", sl.get("mode") == "stub" and sl.get("matches"), sl)

        os.environ["MCP_DEV_ROLES"] = "MCP.User"
        names_limited = sorted(t.name for t in await client.list_tools())
        expect(
            "knowledge/connectors hidden without roles",
            names_limited == ["memory_get", "whoami"],
            names_limited,
        )
        denied_kb = await client.call_tool("kb_list", {}, raise_on_error=False)
        expect(
            "kb_list refused without Knowledge role",
            denied_kb.is_error and "MCP.Knowledge.Read" in denied_kb.content[0].text,
            denied_kb,
        )

    rows = [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines()]
    expect("denied call is logged", rows[-1]["status"] == "denied" and rows[-1]["tool"] == "kb_list", rows[-1])
    expect("log records the caller", all("user_upn" in r and "client_app" in r for r in rows), rows[0])


async def entra_mode() -> None:
    import httpx2 as httpx

    from server import mcp

    app = mcp.http_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://mcp.example.com"
    ) as http:
        unauth = await http.post(
            "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            headers={"accept": "application/json, text/event-stream"},
        )
        challenge = unauth.headers.get("www-authenticate", "")
        expect("/mcp without token -> 401", unauth.status_code == 401, unauth.status_code)
        expect("401 points to resource metadata", "resource_metadata" in challenge, challenge)

        prm = await http.get("/.well-known/oauth-protected-resource/mcp")
        expect("protected resource metadata published", prm.status_code == 200, prm.status_code)
        scopes = prm.json().get("scopes_supported", []) if prm.status_code == 200 else []
        expect("advertises the API scope", scopes == ["mcp.access"], scopes)

        asm = await http.get("/.well-known/oauth-authorization-server")
        meta = asm.json() if asm.status_code == 200 else {}
        expect("authorization server metadata published", asm.status_code == 200, asm.status_code)
        expect("PKCE S256 advertised", "S256" in meta.get("code_challenge_methods_supported", []), meta)
        expect(
            "client registration available (proxy covers Entra's missing DCR)",
            bool(meta.get("registration_endpoint")),
            meta,
        )

        authorize = await http.get(
            "/authorize",
            params={
                "response_type": "code",
                "client_id": "unregistered",
                "redirect_uri": "http://localhost:8080/callback",
                "code_challenge": "x" * 43,
                "code_challenge_method": "S256",
                "state": "s",
            },
        )
        expect("unknown client cannot start sign-in", authorize.status_code >= 400, authorize.status_code)


if __name__ == "__main__":
    if sys.argv[1:] == ["--entra"]:
        asyncio.run(entra_mode())
    else:
        asyncio.run(dev_mode())
        env = {
            **os.environ,
            "MCP_AUTH": "entra",
            "MCP_CALL_LOG": str(LOG),
            "ENTRA_TENANT_ID": "00000000-0000-0000-0000-0000000000aa",
            "ENTRA_CLIENT_ID": "00000000-0000-0000-0000-000000000001",
            "ENTRA_CLIENT_SECRET": "dummy-secret-for-offline-test",
            "MCP_JWT_SIGNING_KEY": "dummy-signing-key-for-offline-test",
            "MCP_BASE_URL": "https://mcp.example.com",
            "FASTMCP_HOME": tempfile.mkdtemp(),
        }
        child = subprocess.run(
            [sys.executable, __file__, "--entra"], env=env, capture_output=True, text=True
        )
        print(child.stdout, end="")
        if child.returncode or "FAIL" in child.stdout:
            fails += 1
            print(child.stderr[-2000:])
    print("all passed" if not fails else f"{fails} failed")
    sys.exit(1 if fails else 0)
