---
title: Benchmark agent analytics queries
description: Measure latency and throughput for a repeatable mix of agent observability queries at increasing concurrency.
weight: 8
layout: learningpathall
---

## Benchmark agent analytics queries

Run a mix of queries on the agent telemetry with one to eight concurrent clients. Use `clickhouse-benchmark` to see how adding clients affects the number of queries ClickHouse completes per second and how long those queries take.

Create a workload file with one SQL query per line.

```bash
cat > ~/clickhouse-agent-lab/sql/agent-queries.tsv <<'EOF'
SELECT prompt_version, quantile(0.50)(total_latency_ms), quantile(0.95)(total_latency_ms), quantile(0.99)(total_latency_ms) FROM agent_events GROUP BY prompt_version
SELECT agent_name, count(), countIf(status != 'success') FROM agent_events GROUP BY agent_name ORDER BY agent_name
SELECT tool_name, quantile(0.95)(tool_latency_ms) FROM agent_events GROUP BY tool_name ORDER BY tool_name
SELECT toStartOfHour(event_time), avg(total_latency_ms), countIf(status = 'timeout') FROM agent_events GROUP BY 1 ORDER BY 1
EOF
```

Record the installed ClickHouse package versions.

```bash
dpkg-query -W clickhouse-client clickhouse-common-static \
  | tee ~/clickhouse-agent-lab/results/clickhouse-benchmark-version.txt
```

Your output should look similar to the following. The version numbers depend on the installed packages.

```output
clickhouse-client	26.11.13.2
clickhouse-common-static	26.11.13.2
```

Review the benchmark utility's available options.

```bash
clickhouse-benchmark --help
```

Warm the table data and compiled query paths before measuring the custom workload:

```bash
clickhouse-client --database agent_observability \
  --query "SELECT count(), avg(total_latency_ms) FROM agent_events"
```

The expected output is shown below. It contains the event count followed by the mean recorded latency in milliseconds.

```output
10000000	536.9998
```

Choose a per-query thread limit equal to one quarter of the available logical CPUs, with a minimum of one:

```bash
AGENT_QUERY_THREADS=$(( $(nproc) / 4 ))
if [ "$AGENT_QUERY_THREADS" -lt 1 ]; then AGENT_QUERY_THREADS=1; fi
printf 'Logical CPUs: %s\nThreads per query: %s\n' "$(nproc)" "$AGENT_QUERY_THREADS" \
  | tee ~/clickhouse-agent-lab/results/agent-benchmark-controls.txt
```

Your output should look similar to the following. The example uses a system with 136 logical CPUs and a limit of 34 threads per query.

```output
Logical CPUs: 136
Threads per query: 34
```

Run 200 queries at concurrency levels one, two, four, and eight. Keep the dataset and per-query thread limit unchanged:

```bash
for AGENT_CONCURRENCY in 1 2 4 8; do
  clickhouse-benchmark \
    --database agent_observability \
    --concurrency "$AGENT_CONCURRENCY" \
    --iterations 200 \
    --randomize \
    --per-query \
    --client-side-time \
    --max_threads "$AGENT_QUERY_THREADS" \
    < ~/clickhouse-agent-lab/sql/agent-queries.tsv \
    2>&1 | tee "$HOME/clickhouse-agent-lab/results/agent-concurrency-${AGENT_CONCURRENCY}.txt"
done
```

For each concurrency level, record QPS and client-side p50, p95, and p99 latency from the final `Queries executed: 200 (100%)` summary. Use the `Per-query statistics` section to check for errors and compare individual query types.

Summarize your output in a table like the one below. The example uses a limit of 34 threads per query. All four runs completed 200 queries with zero errors.

| Concurrent clients | QPS | p50 (ms) | p95 (ms) | p99 (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 27.189 | 35 | 59 | 73 |
| 2 | 56.183 | 32 | 54 | 68 |
| 4 | 116.069 | 30 | 53 | 67 |
| 8 | 281.706 | 21 | 45 | 59 |

Eight clients delivered the highest throughput of the tested levels, and p95 fell from 59 ms at one client to 45 ms at eight clients. The four query types were sampled in different proportions at each level, and each run was short. Repeat the benchmark with more iterations to check whether the pattern holds.

{{% notice Important %}}
Do not compare these warm custom-workload results with ClickBench cold-query results. They use different queries, cache controls, and reporting methods.
{{% /notice %}}

## What you've accomplished

You measured a controlled agent analytics workload while changing only query concurrency. Next, you will run ClickBench as a standardized platform baseline.
