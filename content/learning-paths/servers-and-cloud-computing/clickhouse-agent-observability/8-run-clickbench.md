---
title: Run the ClickBench baseline
description: Run the official ClickBench automation and preserve the workload version and raw results for comparison.
weight: 9
layout: learningpathall
---

## Run the ClickBench baseline

ClickBench uses almost 100 million anonymized web analytics records and 43 analytical queries. It complements the agent workload with a standard result format and published reference results.

{{% notice Warning %}}
Run this page on a dedicated AGI test system. The official automation downloads a large dataset, configures and restarts ClickHouse, creates or replaces the `default.hits` table, and drops the Linux page cache while measuring cold queries. It does not replace the `agent_observability` database, but it can affect other work running on the machine.
{{% /notice %}}

Confirm that the data volume has enough free space:

```bash
df -h /var/lib/clickhouse
```

Clone the official repository and record the exact commit:

```bash
cd ~
git clone https://github.com/ClickHouse/ClickBench.git
cd ClickBench
git rev-parse HEAD | tee ~/clickhouse-agent-lab/results/clickbench-commit.txt
```

The `clickhouse/benchmark.sh` entry point installs any missing components, downloads the partitioned Parquet dataset, loads it, runs cold and hot query attempts, and performs a concurrent QPS test.

Limit individual queries to five minutes and shorten the supplementary concurrency test to one minute for an initial validation run:

```bash
cd ~/ClickBench/clickhouse
BENCH_QUERY_TIMEOUT=300 BENCH_CONCURRENT_DURATION=60 ./benchmark.sh \
  2>&1 | tee ~/clickhouse-agent-lab/results/clickbench.log
```

The run can take considerably longer than the other pages. Its duration depends on network, storage, and compute performance.

Inspect the parseable result lines after the run finishes:

```bash
grep -E '^Load time:|^Data size:|^Startup time:|^Concurrent QPS:|^\[' \
  ~/clickhouse-agent-lab/results/clickbench.log
```

Each query result contains three timings. ClickBench treats the first as the cold run and uses the faster of the second and third for its hot-run comparison. Retain the complete log, system information, ClickHouse version, and ClickBench commit together.

For a publication-quality result, rerun the unmodified concurrency duration on an otherwise idle machine. Use a new output file so the validation run remains available:

```bash
BENCH_QUERY_TIMEOUT=300 ./benchmark.sh \
  2>&1 | tee ~/clickhouse-agent-lab/results/clickbench-full.log
```

## What you've accomplished

You produced a standard ClickBench baseline and preserved enough version and system information to reproduce it. Next, you will combine the benchmark evidence without mixing unlike metrics.
