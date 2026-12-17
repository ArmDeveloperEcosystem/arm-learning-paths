---
title: Create the agent telemetry schema
description: Create a MergeTree table designed for prompt, agent, status, and time-based investigations.
weight: 5
layout: learningpathall
---

## Create the table definition

After setting up ClickHouse, set up the schema for agent telemetry.

You'll store one row per simulated support request in a ClickHouse `MergeTree` table. The schema gives you the fields that are needed to compare prompt versions. You'll also use the fields to investigate which stages, agents, and tools contribute to the slowdown.

Create a SQL file for the database and event table:

```bash
cat > ~/clickhouse-agent-lab/sql/create-agent-schema.sql <<'EOF'
CREATE DATABASE IF NOT EXISTS agent_observability;

CREATE TABLE IF NOT EXISTS agent_observability.agent_events
(
    event_time DateTime64(3),
    trace_id UInt64,
    agent_name LowCardinality(String),
    prompt_version LowCardinality(String),
    model LowCardinality(String),
    tool_name LowCardinality(String),
    status Enum8('success' = 1, 'timeout' = 2, 'error' = 3),
    input_tokens UInt32,
    output_tokens UInt32,
    model_latency_ms UInt32,
    retrieval_latency_ms UInt32,
    tool_latency_ms UInt32,
    total_latency_ms UInt32
)
ENGINE = MergeTree
PARTITION BY toYYYYMM(event_time)
ORDER BY (agent_name, prompt_version, event_time, trace_id);
EOF

clickhouse-client --multiquery < ~/clickhouse-agent-lab/sql/create-agent-schema.sql
```

The sorting key starts with fields that are used frequently in filters and comparisons. Time and trace ID make records within those groups efficient to scan. Monthly partitions support time-based data management without creating many small partitions.

The bounded string dimensions use dictionary encoding through `LowCardinality(String)`. The `status` field uses an `Enum8`. Non-negative measurements use compact unsigned types.

## Verify schema creation

Inspect the stored table definition:

```bash
clickhouse-client --query "SHOW CREATE TABLE agent_observability.agent_events"
```

Check that the table exists and inspect its row count:

```bash
clickhouse-client --query "
SELECT database, name, engine, total_rows
FROM system.tables
WHERE database = 'agent_observability'
FORMAT PrettyCompact"
```

The expected output for a newly created table is:

```output
┌─database────────────┬─name─────────┬─engine────┬─total_rows─┐
│ agent_observability │ agent_events │ MergeTree │          0 │
└─────────────────────┴──────────────┴───────────┴────────────┘
```

The `MergeTree` engine matches the table definition. A new table has `0` rows. If you're repeating the Learning Path, the existing table might still contain synthetic events. Clear the table before loading a fresh dataset.

## What you've accomplished and what's next

You've created a column-oriented schema that's aligned with the investigation queries. 

Next, you'll generate ten million deterministic agent events directly inside ClickHouse.
