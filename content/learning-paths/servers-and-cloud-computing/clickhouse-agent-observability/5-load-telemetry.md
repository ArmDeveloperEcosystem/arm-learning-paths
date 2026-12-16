---
title: Generate and load agent telemetry
description: Populate ClickHouse with deterministic agent events containing a controlled prompt-version regression.
weight: 6
layout: learningpathall
---

## Generate synthetic support events

After creating the schema, generate and load agent telemetry. 

Use SQL to generate ten million synthetic support events directly in ClickHouse. Generate seven million for prompt version `v1` and three million for `v2`. After loading the table, verify that split and check how much space the data uses.

Create the ingestion query:

```bash
cat > ~/clickhouse-agent-lab/sql/load-agent-events.sql <<'EOF'
INSERT INTO agent_observability.agent_events
WITH
    number >= 7000000 AS is_v2,
    toUInt32(180 + (number % 120)) AS model_ms,
    toUInt32(if(is_v2, 350 + (number % 300), 40 + (number % 80))) AS retrieval_ms,
    toUInt32(25 + (number % 90)) AS tool_ms,
    multiIf(
        is_v2 AND number % 20 = 0, 'timeout',
        number % 500 = 0, 'error',
        'success'
    ) AS event_status
SELECT
    toDateTime64('2026-01-01 00:00:00', 3) + toIntervalMillisecond(number * 10),
    number + 1,
    multiIf(number % 3 = 0, 'support-agent', number % 3 = 1, 'returns-agent', 'billing-agent'),
    if(is_v2, 'v2', 'v1'),
    if(number % 5 = 0, 'model-b', 'model-a'),
    multiIf(number % 4 = 0, 'vector-search', number % 4 = 1, 'customer-records', number % 4 = 2, 'ticketing', 'none'),
    event_status,
    toUInt32(500 + (number % 1500)),
    toUInt32(80 + (number % 420)),
    model_ms,
    retrieval_ms,
    tool_ms,
    model_ms + retrieval_ms + tool_ms + if(event_status = 'timeout', 1500, 0)
FROM numbers_mt(10000000);
EOF
```

Reset the lab table, then measure the insertion and save the client timing:

```bash
(
  set -o pipefail
  clickhouse-client --query "TRUNCATE TABLE agent_observability.agent_events SYNC" &&
    /usr/bin/time -v clickhouse-client --time \
      < ~/clickhouse-agent-lab/sql/load-agent-events.sql \
      2>&1 | tee ~/clickhouse-agent-lab/results/agent-ingest.txt
)
```

The reset deletes all rows in `agent_observability.agent_events`. It runs before the timer so that each completed run measures one ten-million-row insert.

The output is similar to: 

```output
0.271
    Command being timed: "clickhouse-client --time"
    ...
    Elapsed (wall clock) time (h:mm:ss or m:ss): 0:00.35
    ...
    Maximum resident set size (kbytes): 139264
    ...
    Exit status: 0
```

In this example run, ClickHouse Client reported a query time of 0.271 seconds. GNU `time` measured 0.35 seconds of wall-clock time for the entire client invocation, including startup and connection setup. Its peak memory figure applies to the client process. The server generates and inserts the rows, so the client memory figure doesn't capture server memory use. 

Insertion time varies with hardware and ClickHouse version.

## Validate insertion of synthetic support events

Validate the row count and the intended 70 to 30 prompt-version split:

```bash
clickhouse-client --query "
SELECT
    count() AS events,
    countIf(prompt_version = 'v1') AS v1_events,
    countIf(prompt_version = 'v2') AS v2_events
FROM agent_observability.agent_events
FORMAT PrettyCompact"
```

The expected output is:

```output
┌───events─┬─v1_events─┬─v2_events─┐
│ 10000000 │   7000000 │   3000000 │
└──────────┴───────────┴───────────┘
```

Check the compressed and uncompressed storage size:

```bash
clickhouse-client --query "
SELECT
    formatReadableSize(sum(data_compressed_bytes)) AS compressed,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS compression_ratio
FROM system.parts
WHERE active AND database = 'agent_observability' AND table = 'agent_events'
FORMAT PrettyCompact"
```

The output for the active table parts is similar to:

```output
┌─compressed─┬─uncompressed─┬─compression_ratio─┐
│ 81.23 MiB  │ 429.28 MiB   │              5.28 │
└────────────┴──────────────┴───────────────────┘
```

In this example run, the compression ratio was `5.28`. This means that the uncompressed data was 5.28 times the size of the compressed data. Record the values from your own run. The reported sizes can vary across ClickHouse versions.

## What you've accomplished and what's next

You've loaded ten million reproducible events and verified their distribution and storage footprint.

Next, you'll query the data to locate the simulated regression.
