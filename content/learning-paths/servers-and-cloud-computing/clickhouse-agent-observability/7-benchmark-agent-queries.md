---
title: Benchmark agent analytics queries
description: Measure latency and throughput for a repeatable mix of agent observability queries at increasing concurrency.
weight: 8
layout: learningpathall
---

## Set up queries for the benchmark

After investigating regression and latency between prompt versions, benchmark agent queries at increasing concurrency.

Run a mix of queries on the agent telemetry with one to eight concurrent clients. Use `clickhouse-benchmark` to see how adding clients affects the number of queries ClickHouse completes per second and how long those queries take.

Create a workload file with one SQL query per line:

```bash
cat > ~/clickhouse-agent-lab/sql/agent-queries.tsv <<'EOF'
SELECT prompt_version, quantile(0.50)(total_latency_ms), quantile(0.95)(total_latency_ms), quantile(0.99)(total_latency_ms) FROM agent_events GROUP BY prompt_version
SELECT agent_name, count(), countIf(status != 'success') FROM agent_events GROUP BY agent_name ORDER BY agent_name
SELECT tool_name, quantile(0.95)(tool_latency_ms) FROM agent_events GROUP BY tool_name ORDER BY tool_name
SELECT toStartOfHour(event_time), avg(total_latency_ms), countIf(status = 'timeout') FROM agent_events GROUP BY 1 ORDER BY 1
EOF
```

## Set up the benchmark

Record the installed ClickHouse package versions:

```bash
dpkg-query -W clickhouse-client clickhouse-common-static \
  | tee ~/clickhouse-agent-lab/results/clickhouse-benchmark-version.txt
```

The output is similar to: 

```output
clickhouse-client	26.11.13.2
clickhouse-common-static	26.11.13.2
```
The version numbers depend on the installed packages.


Review the available options of the benchmark utility:

```bash
clickhouse-benchmark --help
```

Warm the table data and compiled query paths before measuring the custom workload:

```bash
clickhouse-client --database agent_observability \
  --query "SELECT count(), avg(total_latency_ms) FROM agent_events"
```

The expected output is: 

```output
10000000	536.9998
```

It contains the event count, followed by the mean recorded latency in milliseconds.

Choose a per-query thread limit equal to one quarter of the available logical CPUs, with a minimum of one:

```bash
AGENT_QUERY_THREADS=$(( $(nproc) / 4 ))
if [ "$AGENT_QUERY_THREADS" -lt 1 ]; then AGENT_QUERY_THREADS=1; fi
printf 'Logical CPUs: %s\nThreads per query: %s\n' "$(nproc)" "$AGENT_QUERY_THREADS" \
  | tee ~/clickhouse-agent-lab/results/agent-benchmark-controls.txt
```

The output is similar to: 

```output
Logical CPUs: 136
Threads per query: 34
```
The example uses a system with 136 logical CPUs and a limit of 34 threads per query.

## Run the benchmark

Run 200 queries at concurrency levels one, two, four, and eight. The benchmark cycles through the file in order, scheduling each of the four queries 50 times per run. 

Keep the dataset and per-query thread limit unchanged:

```bash
for AGENT_CONCURRENCY in 1 2 4 8; do
  clickhouse-benchmark \
    --database agent_observability \
    --concurrency "$AGENT_CONCURRENCY" \
    --iterations 200 \
    --delay 0 \
    --per-query \
    --client-side-time \
    --max_threads "$AGENT_QUERY_THREADS" \
    < ~/clickhouse-agent-lab/sql/agent-queries.tsv \
    2>&1 | tee "$HOME/clickhouse-agent-lab/results/agent-concurrency-${AGENT_CONCURRENCY}.txt"
done
```

For each concurrency level, record queries per second (QPS) and client-side p50, p95, and p99 latency from the final `Queries executed: 200 (100%)` summary. Convert latency from seconds to milliseconds. Use `Per-query statistics` to confirm that each query completed 50 times without errors and compare individual query types.

The following example output is from an Arm AGI run. Each concurrency level completed all 200 queries with zero errors:

| Concurrent clients | QPS | p50 (ms) | p95 (ms) | p99 (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 14.084 | 65 | 93 | 98 |
| 2 | 28.612 | 65 | 90 | 92 |
| 4 | 59.206 | 61 | 88 | 92 |
| 8 | 320.857 | 16 | 53 | 64 |

In this run, eight clients had the highest throughput and lowest p95. Throughput rose about 5.4× from four to eight clients. Each level ran once, and the eight-client run finished in under a second. To check whether the jump repeats, run longer trials in multiples of four iterations. Vary the order of the concurrency levels.

{{% notice Important %}}
Don't compare these warm custom-workload results with ClickBench cold-query results. They use different queries, cache controls, and reporting methods.
{{% /notice %}}

## What you've accomplished and what's next

You've measured a controlled agent analytics workload while changing only query concurrency.

Next, you'll run ClickBench as a standardized platform baseline.
