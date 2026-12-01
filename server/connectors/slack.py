"""Slack connector stubs (fixture-backed).

No tokens. No outbound HTTP. When you are ready to go live, replace each function
with Slack Web API calls and load the bot token from Key Vault — never from this repo.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def search_messages(query: str, max_hits: int = 20) -> dict[str, Any]:
    """Stub: return fixture message search hits."""
    data = json.loads((FIXTURES / "slack_search.json").read_text(encoding="utf-8"))
    matches = data.get("matches", [])[:max_hits]
    return {"query": query, "mode": "stub", "matches": matches}


def read_channel(channel: str, max_messages: int = 50) -> dict[str, Any]:
    """Stub: return fixture channel history. Echoes the requested channel name."""
    data = json.loads((FIXTURES / "slack_channel.json").read_text(encoding="utf-8"))
    messages = data.get("messages", [])[:max_messages]
    return {"mode": "stub", "channel": channel, "messages": messages}
