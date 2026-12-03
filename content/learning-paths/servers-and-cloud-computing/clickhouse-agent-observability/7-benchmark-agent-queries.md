---
title: Benchmark agent analytics queries
description: Measure latency and throughput for a repeatable mix of agent observability queries at increasing concurrency.
weight: 8
layout: learningpathall
---

## Benchmark agent analytics queries

The `clickhouse-benchmark` utility sends SQL queries repeatedly and reports throughput and latency percentiles. Create a one-query-per-line workload file:

```bash
cat > ~/clickhouse-agent-lab/sql/agent-queries.tsv <<'EOF'
SELECT prompt_version, quantile(0.50)(total_latency_ms), quantile(0.95)(total_latency_ms), quantile(0.99)(total_latency_ms) FROM agent_events GROUP BY prompt_version
SELECT agent_name, count(), countIf(status != 'success') FROM agent_events GROUP BY agent_name ORDER BY agent_name
SELECT tool_name, quantile(0.95)(tool_latency_ms) FROM agent_events GROUP BY tool_name ORDER BY tool_name
SELECT toStartOfHour(event_time), avg(total_latency_ms), countIf(status = 'timeout') FROM agent_events GROUP BY 1 ORDER BY 1
EOF
```

Record the benchmark utility version and available options:

```bash
clickhouse-benchmark --version | tee ~/clickhouse-agent-lab/results/clickhouse-benchmark-version.txt
clickhouse-benchmark --help | head -40
```

Warm the table data and compiled query paths before measuring the custom workload:

```bash
clickhouse-client --database agent_observability \
  --query "SELECT count(), avg(total_latency_ms) FROM agent_events"
```

Choose a per-query thread limit equal to one quarter of the available logical CPUs, with a minimum of one:

```bash
AGENT_QUERY_THREADS=$(( $(nproc) / 4 ))
if [ "$AGENT_QUERY_THREADS" -lt 1 ]; then AGENT_QUERY_THREADS=1; fi
printf 'Logical CPUs: %s\nThreads per query: %s\n' "$(nproc)" "$AGENT_QUERY_THREADS" \
  | tee ~/clickhouse-agent-lab/results/agent-benchmark-controls.txt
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

For each concurrency level, record QPS and the p50, p95, and p99 latency values. Throughput can rise with concurrency while tail latency also increases, so report both.

{{% notice Important %}}
Do not compare these warm custom-workload results with ClickBench cold-query results. They use different queries, cache controls, and reporting methods.
{{% /notice %}}

## What you've accomplished

You measured a controlled agent analytics workload while changing only query concurrency. Next, you will run ClickBench as a standardized platform baseline.
