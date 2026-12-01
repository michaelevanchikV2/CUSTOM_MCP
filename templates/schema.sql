/* MCP platform tables (Azure SQL Database or SQL Server 2022).
   Design only — test in a dedicated database first.
   Business data stays elsewhere; these tables hold the platform's own log, memory and job state. */

CREATE SCHEMA mcp;
GO

CREATE TABLE mcp.tool_call (
    call_id         uniqueidentifier NOT NULL CONSTRAINT pk_tool_call PRIMARY KEY NONCLUSTERED DEFAULT NEWSEQUENTIALID(),
    event_time      datetime2(3)     NOT NULL,
    tool            varchar(100)     NOT NULL,
    user_oid        uniqueidentifier NULL,
    user_upn        nvarchar(256)    NULL,
    caller_kind     varchar(20)      NOT NULL,    -- 'user' | 'service'
    client_app_id   varchar(64)      NULL,
    environment     varchar(20)      NOT NULL,    -- 'dev' | 'prod'
    tool_input      nvarchar(max)    NULL,
    tool_output     nvarchar(max)    NULL,
    output_chars    int              NULL,
    status          varchar(10)      NOT NULL,    -- 'ok' | 'error' | 'denied'
    error_type      varchar(200)     NULL,
    duration_ms     int              NOT NULL,
    memory_miss     bit              NULL,
    memory_partial  bit              NULL,
    memory_denied   bit              NULL,        -- clearance wall hit
    CONSTRAINT ck_tool_call_input  CHECK (tool_input  IS NULL OR ISJSON(tool_input)  = 1),
    CONSTRAINT ck_tool_call_output CHECK (tool_output IS NULL OR ISJSON(tool_output) = 1)
);
CREATE CLUSTERED INDEX cx_tool_call_time ON mcp.tool_call (event_time);
CREATE INDEX ix_tool_call_tool ON mcp.tool_call (tool, event_time) INCLUDE (status, memory_miss, memory_denied);
GO

CREATE VIEW mcp.memory_demand AS
SELECT call_id, event_time,
       JSON_VALUE(tool_input, '$.query') AS question,
       memory_miss, memory_partial, memory_denied
FROM mcp.tool_call
WHERE tool = 'memory_get' AND status = 'ok';
GO

CREATE VIEW mcp.tool_call_daily AS
SELECT CAST(event_time AS date) AS activity_date, tool, status,
       COUNT(*) AS calls,
       COUNT(DISTINCT user_oid) AS users,
       SUM(CASE WHEN memory_miss = 1 THEN 1 ELSE 0 END) AS memory_misses,
       SUM(CASE WHEN memory_denied = 1 THEN 1 ELSE 0 END) AS memory_denials,
       AVG(CAST(duration_ms AS bigint)) AS avg_ms,
       MAX(duration_ms) AS max_ms
FROM mcp.tool_call
GROUP BY CAST(event_time AS date), tool, status;
GO

CREATE TABLE mcp.memory_fact (
    fact_id        varchar(128)   NOT NULL CONSTRAINT pk_memory_fact PRIMARY KEY,
    statement      nvarchar(4000) NOT NULL,
    category       varchar(100)   NOT NULL,
    scope          nvarchar(400)  NOT NULL,   -- human-readable domain
    evidence       nvarchar(max)  NOT NULL CONSTRAINT ck_fact_evidence CHECK (ISJSON(evidence) = 1),
    status         varchar(12)    NOT NULL CONSTRAINT ck_fact_status CHECK (status IN ('proposed','verified','disputed','superseded')),
    memory_type    varchar(16)    NOT NULL DEFAULT 'fact' CONSTRAINT ck_fact_type CHECK (memory_type IN ('fact','interpretation','failure_guard')),
    sensitivity    varchar(20)    NOT NULL DEFAULT 'public_internal'
        CONSTRAINT ck_fact_sensitivity CHECK (sensitivity IN ('public_internal','scoped','restricted')),
    scope_ids      nvarchar(max)  NOT NULL DEFAULT '[]' CONSTRAINT ck_fact_scope_ids CHECK (ISJSON(scope_ids) = 1),
    verified_at    date           NULL,
    review_after   date           NULL,
    verification   nvarchar(2000) NOT NULL DEFAULT '',
    verified_by    nvarchar(256)  NULL,
    valid_from     date           NULL,
    valid_to       date           NULL,
    supersedes     nvarchar(max)  NULL CONSTRAINT ck_fact_supersedes CHECK (supersedes IS NULL OR ISJSON(supersedes) = 1),
    conflicts_with nvarchar(max)  NULL CONSTRAINT ck_fact_conflicts  CHECK (conflicts_with IS NULL OR ISJSON(conflicts_with) = 1),
    row_version    rowversion,
    sys_start      datetime2 GENERATED ALWAYS AS ROW START NOT NULL,
    sys_end        datetime2 GENERATED ALWAYS AS ROW END   NOT NULL,
    PERIOD FOR SYSTEM_TIME (sys_start, sys_end),
    CONSTRAINT ck_fact_verified CHECK (
        status <> 'verified'
        OR (verified_at IS NOT NULL AND review_after IS NOT NULL AND review_after >= verified_at AND LEN(verification) > 0))
) WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = mcp.memory_fact_history));
GO

CREATE FUNCTION mcp.servable_facts (@as_of date)
RETURNS TABLE AS RETURN
SELECT fact_id, statement, category, scope, status, sensitivity, scope_ids
FROM mcp.memory_fact
WHERE (valid_from IS NULL OR valid_from <= @as_of)
  AND (valid_to   IS NULL OR valid_to   >= @as_of)
  AND ((status = 'verified' AND review_after >= @as_of) OR status = 'disputed');
GO

/* Optional: map Entra oid -> allowed scope IDs. Replace with your ACL source if you already have one. */
CREATE TABLE mcp.caller_scope (
    user_oid    uniqueidentifier NOT NULL,
    scope_id    varchar(128)     NOT NULL,
    granted_at  datetime2(3)     NOT NULL DEFAULT SYSUTCDATETIME(),
    CONSTRAINT pk_caller_scope PRIMARY KEY (user_oid, scope_id)
);
GO

CREATE TABLE mcp.job_state (
    job_name     varchar(100)  NOT NULL CONSTRAINT pk_job_state PRIMARY KEY,
    watermark    datetime2(3)  NOT NULL,
    open_items   nvarchar(max) NOT NULL DEFAULT '[]' CONSTRAINT ck_job_open CHECK (ISJSON(open_items) = 1),
    last_run_at  datetime2(3)  NULL,
    last_outcome nvarchar(400) NULL
);
GO

CREATE ROLE mcp_server;
GRANT INSERT ON mcp.tool_call TO mcp_server;
GRANT SELECT ON mcp.servable_facts TO mcp_server;
GRANT SELECT ON mcp.caller_scope TO mcp_server;

CREATE ROLE mcp_learning_job;
GRANT SELECT ON mcp.memory_demand TO mcp_learning_job;
GRANT SELECT, INSERT, UPDATE ON mcp.memory_fact TO mcp_learning_job;
GRANT SELECT, INSERT, UPDATE ON mcp.job_state TO mcp_learning_job;

CREATE ROLE mcp_analyst;
GRANT SELECT ON mcp.tool_call_daily TO mcp_analyst;
GO
