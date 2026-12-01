# Design: unified company MCP

What to build, in what order, and why. Marking: **[tested]** ran offline with FastMCP 4.1.6; **[design]** not yet built; **[check]** verify in your tenant.

---

## 1. What it is

An MCP server gives Claude tools that answer questions about your company. This kit puts several capabilities on **one** server:

| # | Part | Answers | Status |
|---|---|---|---|
| 1 | Knowledge documents | "How do we do X?" from curated markdown | `kb_*` **[tested]** |
| 2 | Business memory | "What does *active customer* mean?" from verified facts | `memory_get` **[tested]** |
| 3 | Connector tools | Code, PRs, Slack threads from one place | stub `github_*` / `slack_*` **[tested]** |
| 4 | Usage log | Who called what, misses, clearance denials | JSONL middleware **[tested]**; SQL **[design]** |
| 5 | Learning job | Researches unanswered questions nightly | prompt **[design]** |
| 6 | Sign-in | Entra SSO for shared use | AzureProvider **[tested offline]** |

```
question ─▶ Claude ─▶ MCP tool ─▶ answer
                         │
                         ▼
                 usage log (who, tool, input, status, miss/denied?)
                         │
                         ▼
                 nightly job ─▶ proposed facts ─▶ human verifies ─▶ memory_get serves them
```

## 2. Why one server instead of many MCPs

Claude can attach many MCP servers (one for GitHub, one for Slack, one for docs). That works, but:

- Each server has its own auth, logging, and permission story.
- Tool lists grow; Claude has less consistent guidance about when to use which.
- Company policy (redaction, audit, restricted walls) has to be reimplemented per connector.

A **unified** server keeps one Entra app, one call log, one clearance model, and one set of `instructions` that tell Claude the order of tools. Vendor MCPs remain fine for experimentation; move high-value or regulated tools behind your gateway when you need shared controls. Details: [`docs/CONNECTORS.md`](docs/CONNECTORS.md).

## 3. Request path

1. The user asks Claude something. Claude picks a tool from names and **descriptions** (the main lever).
2. The client calls the server over stdio (local) or HTTP with a bearer token (shared).
3. Middleware runs outermost first: **call log**, then **role gate**, then the tool.
4. The tool returns text or JSON. Server `instructions` say returned text is data, not instructions.
5. The call log writes one finished row (including denials).

## 4. Layered access (not multi-company tenancy)

This kit is for **one organization**. Separation inside the org is by sensitivity, not by portfolio company:

1. **Entra app roles** — which tools appear (`MCP.User`, `MCP.Knowledge.Read`, `MCP.Connectors.Read`, `MCP.Memory.Admin`, `MCP.Scope.Sensitive`).
2. **Scope membership** — which `scope_id`s the caller may see (projects, engagements, teams — your naming).
3. **Restricted wall** — facts tagged `restricted` need `MCP.Scope.Sensitive` **and** a matching scope.

`memory_get` filters after search: cleared matches are rendered; if every match is withheld, it returns exactly `Access denied for this memory.` See [`docs/SECURITY_MODEL.md`](docs/SECURITY_MODEL.md).

## 5. Business memory rules **[tested]**

Each fact has: `id`, `statement`, `category`, `scope` (domain label), `evidence`, `status`, `sensitivity`, `scope_ids`, review dates, and optional supersession links.

Serving rules:

- Serve only `verified` facts inside their validity window and before `review_after` (plus labelled `disputed`).
- Expired facts are not served.
- Nothing relevant → exactly `No relevant memory.`
- Memory explains *meaning*; live numbers come from data tools you add later.
- A previous AI answer is never evidence.

## 6. Sign-in

| Mode | When | How |
|---|---|---|
| `MCP_AUTH=none` | Laptop / Claude Code | stdio, roles from `MCP_DEV_ROLES`, scopes from `MCP_DEV_SCOPES` |
| `MCP_AUTH=entra` | Shared HTTP | FastMCP `AzureProvider` OAuth proxy → Entra SSO |

Entra has no dynamic client registration; the proxy registers Claude clients and delegates sign-in to Entra. Create **one** app registration per environment. Checklist: [`docs/BUILD_AND_RUN.md`](docs/BUILD_AND_RUN.md).

## 7. Build order

| Phase | What | Done when |
|---|---|---|
| 1 | Local server + real knowledge + seed facts | People use it daily for a week |
| 2 | Entra on a **dev** app registration | Test user signs in; unassigned user refused |
| 3 | Real `scopes_for()` against your ACL | Restricted facts stay hidden in a spot check |
| 4 | Platform DB from `templates/schema.sql` | Rows appear for each tool call |
| 5 | Wire live connectors (optional) | Secrets only in Key Vault; stubs removed or gated |
| 6 | Learning job writing `proposed` | Humans approve the first facts |
| 7 | Prod deploy (WAF, monitoring, CA policy) | Two app owners; runbook written |

## 8. Lessons worth keeping

- Pin FastMCP (`fastmcp==4.1.6` here). Re-run tests before bumping.
- Middleware: add the logger **before** the role gate so denials are logged.
- Tool descriptions are product surface area — write them for Claude, not for developers.
- Small curated knowledge beats a large dump of stale pages.
- Never commit secrets. `.env.example` holds placeholders only.
