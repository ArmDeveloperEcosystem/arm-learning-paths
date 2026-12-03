---
title: Investigate the agent regression
description: Compare prompt versions and isolate the latency stage, tools, and failures responsible for degraded behavior.
weight: 7
layout: learningpathall
---

## Investigate the agent regression

Start with service-level indicators for each prompt version. Calculate the success rate and the p50, p95, and p99 total latency:

```bash
clickhouse-client --query "
SELECT
    prompt_version,
    count() AS requests,
    round(100 * countIf(status = 'success') / count(), 2) AS success_percent,
    quantile(0.50)(total_latency_ms) AS p50_ms,
    quantile(0.95)(total_latency_ms) AS p95_ms,
    quantile(0.99)(total_latency_ms) AS p99_ms
FROM agent_observability.agent_events
GROUP BY prompt_version
ORDER BY prompt_version
FORMAT PrettyCompact"
```

The `v2` group should have lower success and higher tail latency than `v1`. The exact percentile values come from the dataset and ClickHouse's quantile calculation.

Decompose total latency into its three recorded stages:

```bash
clickhouse-client --query "
SELECT
    prompt_version,
    round(avg(model_latency_ms), 1) AS model_ms,
    round(avg(retrieval_latency_ms), 1) AS retrieval_ms,
    round(avg(tool_latency_ms), 1) AS tool_ms,
    round(avg(total_latency_ms), 1) AS total_ms
FROM agent_observability.agent_events
GROUP BY prompt_version
ORDER BY prompt_version
FORMAT PrettyCompact"
```

Compare errors by status to distinguish timeouts from other failures:

```bash
clickhouse-client --query "
SELECT
    prompt_version,
    status,
    count() AS events,
    round(100 * count() / sum(count()) OVER (PARTITION BY prompt_version), 2) AS percent
FROM agent_observability.agent_events
GROUP BY prompt_version, status
ORDER BY prompt_version, status
FORMAT PrettyCompact"
```

Identify whether a particular agent and tool combination has the worst p95 latency:

```bash
clickhouse-client --query "
SELECT
    agent_name,
    tool_name,
    count() AS requests,
    quantile(0.95)(total_latency_ms) AS p95_ms
FROM agent_observability.agent_events
WHERE prompt_version = 'v2'
GROUP BY agent_name, tool_name
ORDER BY p95_ms DESC
LIMIT 12
FORMAT PrettyCompact"
```

The first two comparisons should isolate retrieval as the main latency change and timeouts as the reliability change. Because the generator distributes agents and tools evenly, the last query should not blame a single agent or tool. That negative result is useful: it points to the shared `v2` retrieval behavior.

{{% notice Note %}}
If you use Codex during the investigation, ask it to propose read-only `SELECT` queries and explain each query before you run it. Keep schema changes and system commands under your review.
{{% /notice %}}

## What you've accomplished

You confirmed the regression, separated latency by stage, and ruled out an isolated agent or tool. Next, you will turn these investigation queries into a repeatable concurrent workload.
