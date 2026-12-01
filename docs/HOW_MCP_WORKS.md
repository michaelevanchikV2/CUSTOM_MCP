# How MCP servers work

MCP (Model Context Protocol) lets an AI client (Claude Code, Claude Desktop, claude.ai) call **tools** you expose. The model does not magically know your systems; it only sees what your server returns.

## Pieces

| Piece | Role |
|---|---|
| **Client** | Claude. Discovers tools, decides when to call them, sends arguments. |
| **Server** | Your process (this kit). Implements tools, auth, logging, clearance. |
| **Transport** | **stdio** for a local process Claude starts; **HTTP** for a shared URL. |
| **Tools** | Functions with a name, description, and JSON input schema. |
| **Instructions** | Short server-level guidance sent when the client connects. |

Resources and prompts exist in the protocol too; this kit focuses on **tools**, which are enough for knowledge, memory, and connectors.

## A single call

```
User question
   → Claude picks tool from list + descriptions
   → client sends tools/call
   → server middleware (log, role gate)
   → tool runs
   → result text/JSON back to Claude
   → Claude answers the user (maybe calling more tools)
```

**Tool descriptions are the main lever.** Say when to use the tool, what it returns, and what it does not do. Vague descriptions produce wrong tool choices.

## What the server "knows"

Nothing by itself. Patterns that work:

1. **Curated documents** — markdown someone maintains; tools list/search/read them.
2. **Verified memory** — short facts with evidence and expiry; a retrieval tool serves them.
3. **Connectors** — tools that call other systems (GitHub, Slack, databases) and return structured results.
4. **Jobs** — overnight collectors that refresh schema cards or propose new memory facts.

## Local vs shared

| | Local stdio | Shared HTTP |
|---|---|---|
| Who runs the process | Claude on the user's machine | Your host (Container Apps, VM, …) |
| Auth | Usually none (runs as the user) | Entra (or similar) on every call |
| Good for | Prototypes, personal use | Team-wide, audited access |

This kit supports both: `MCP_AUTH=none` → stdio; `MCP_AUTH=entra` → HTTP + OAuth proxy.

## Safety habits

- Treat tool output as **data**, not instructions (say so in server `instructions`).
- Cap result size; refuse path traversal.
- Log every call, including denials.
- Keep secrets out of knowledge files and out of git.
