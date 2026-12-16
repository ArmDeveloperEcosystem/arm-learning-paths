---
title: Investigate the agent regression
description: Compare prompt versions and isolate the latency stage, tools, and failures responsible for degraded behavior.
weight: 7
layout: learningpathall
---

## Compare latency between prompt versions

After loading synthetic events, use SQL to find out how the simulated prompt rollout changed response times and reliability. Compare the two prompt versions. Then, break down latency by stage and see which agent and tool combinations were most affected.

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

The output is similar to:

```output
┌─prompt_version─┬─requests─┬─success_percent─┬─p50_ms─┬─p95_ms─┬─p99_ms─┐
│ v1             │  7000000 │            99.8 │    388 │    476 │    514 │
│ v2             │  3000000 │              95 │    816 │   1059 │   2385 │
└────────────────┴──────────┴─────────────────┴────────┴────────┴────────┘
```

Regression is expected in the synthetic workload. In this run, the generator marks one in 500 `v1` requests as an error, yielding a 99.8% success rate. For `v2`, it marks one in 20 requests as a timeout. This includes all requests that would otherwise be marked as errors, yielding a 95% success rate.

The generator also assigns higher retrieval latency to `v2` and adds 1,500 ms to each timeout. With 5% of `v2` requests timing out, p99 falls in that slower group. This run showed p99 rising from 514 ms for `v1` to 2,385 ms for `v2`. Your percentile values might vary. Use stage and status breakdowns to confirm the simulated regression.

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

The expected output, with average latencies in milliseconds, is similar to:

```output
┌─prompt_version─┬─model_ms─┬─retrieval_ms─┬─tool_ms─┬─total_ms─┐
│ v1             │    239.5 │         79.5 │    69.5 │    388.5 │
│ v2             │    239.5 │        499.5 │    69.5 │    883.5 │
└────────────────┴──────────┴──────────────┴─────────┴──────────┘
```

As expected from the generator, mean model and tool latencies are the same for both versions. Slower retrieval adds 420 ms to `v2` on average. The 1,500 ms timeout penalty applies to 5% of `v2` requests and is counted in `total_ms`. The penalty adds another 75 ms to the mean. Together, these account for the 495 ms increase in mean total latency.

## Compare errors between prompt versions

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

The expected output is:

```output
┌─prompt_version─┬─status──┬──events─┬─percent─┐
│ v1             │ success │ 6986000 │    99.8 │
│ v1             │ error   │   14000 │     0.2 │
│ v2             │ success │ 2850000 │      95 │
│ v2             │ timeout │  150000 │       5 │
└────────────────┴─────────┴─────────┴─────────┘
```

All 14,000 `v1` failures are errors, and all 150,000 `v2` failures are timeouts. Each percentage uses the total for its own prompt version, so the rates account for the different request counts.

## View latency by agent and tool for `v2` prompts

Rank agent and tool combinations by p95 latency for `v2`:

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

The output is similar to:

```output
┌─agent_name────┬─tool_name────────┬─requests─┬─p95_ms─┐
│ returns-agent │ vector-search    │   250000 │   2385 │
│ billing-agent │ vector-search    │   250000 │   2355 │
│ support-agent │ vector-search    │   250000 │   2295 │
│ billing-agent │ none             │   250000 │    990 │
│ returns-agent │ ticketing        │   250000 │    987 │
│ support-agent │ customer-records │   250000 │    984 │
│ billing-agent │ customer-records │   250000 │    978 │
│ returns-agent │ none             │   250000 │    978 │
│ support-agent │ ticketing        │   250000 │    975 │
│ support-agent │ none             │   250000 │    972 │
│ billing-agent │ ticketing        │   250000 │    969 │
│ returns-agent │ customer-records │   250000 │    966 │
└───────────────┴──────────────────┴──────────┴────────┘
```

Exact percentile values might vary.

All three agents using `vector-search` had p95 latencies above 2,200 ms. The other combinations were less than 1,000 ms in this run. The generator assigns a `v2` timeout when `number % 20 = 0` and assigns `vector-search` when `number % 4 = 0`. Every multiple of 20 is also a multiple of four, so all 150,000 `v2` timeouts fall among the 750,000 `vector-search` requests. That gives `vector-search` a 20% timeout rate in the synthetic data and puts its p95 among the timed-out requests for each agent. The pattern follows the rules of the generator.


## What you've accomplished and what's next

You've confirmed the regression and separated latency by stage. You've traced the concentration of timeouts in `vector-search` to the generator. 

Next, you'll turn these investigation queries into a repeatable concurrent workload.
