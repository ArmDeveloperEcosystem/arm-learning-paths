---
title: Run the ClickBench baseline
description: Run the official ClickBench automation and preserve the workload version and raw results for comparison.
weight: 9
layout: learningpathall
---

## Run the ClickBench baseline

After benchmarking queries at increasing concurrency, run ClickBench for a standardized platform baseline.

Run ClickBench to see how ClickHouse handles a standard analytics workload with almost 100 million anonymized web events and 43 queries. You'll record data load time, cold and warm query timings, and concurrent throughput for comparison with other ClickBench runs.

{{% notice Warning %}}
The official automation downloads a large dataset, configures ClickHouse, and restarts ClickHouse. It creates or replaces the `default.hits` table, and drops the Linux page cache while measuring cold queries. The automation doesn't replace the `agent_observability` database, but it can affect other work running on the machine.
{{% /notice %}}

Confirm that the ClickHouse data volume has enough free space for both the Parquet download and the loaded table:

```bash
df -h /var/lib/clickhouse/user_files /var/lib/clickhouse
```

Clone the official repository into a dedicated directory under `/var/lib/clickhouse/user_files`, then record the exact commit:

```bash
CLICKBENCH_WORKDIR=$(sudo mktemp -d /var/lib/clickhouse/user_files/clickbench.XXXXXX)
sudo chmod 755 "$CLICKBENCH_WORKDIR"
sudo git clone https://github.com/ClickHouse/ClickBench.git "$CLICKBENCH_WORKDIR/ClickBench"
sudo git -C "$CLICKBENCH_WORKDIR/ClickBench" rev-parse HEAD \
  | tee ~/clickhouse-agent-lab/results/clickbench-commit.txt
```
The ClickBench loader creates symlinks in `user_files` to the Parquet files that it downloads into the checkout. Keeping the checkout under `user_files` makes those targets visible to the ClickHouse service when filesystem isolation is enabled.

Use `systemctl` in the `start` and `stop` scripts of the checkout so that ClickBench controls the same service that you started when installing ClickHouse. This lets the benchmark stop the managed server before dropping caches for each cold query.

Record the script diff alongside the ClickBench commit so that you can reproduce the cold-query setup:

```bash
CLICKBENCH_CHECKOUT="$CLICKBENCH_WORKDIR/ClickBench"
printf '%s\n' '#!/bin/bash' 'exec sudo systemctl start clickhouse-server' \
  | sudo tee "$CLICKBENCH_CHECKOUT/clickhouse/start" >/dev/null
printf '%s\n' '#!/bin/bash' 'exec sudo systemctl stop clickhouse-server' \
  | sudo tee "$CLICKBENCH_CHECKOUT/clickhouse/stop" >/dev/null
sudo git -C "$CLICKBENCH_CHECKOUT" diff -- clickhouse/start clickhouse/stop \
  | tee ~/clickhouse-agent-lab/results/clickbench-systemd.patch
```

Before starting ClickBench, test one stop and start cycle:

```bash
sudo bash -c '
  cd "$1" || exit 1
  ./stop || exit 1
  ss -ltnp "sport = :9000"
  ./start && ./check && echo "ClickHouse is ready"
' bash "$CLICKBENCH_CHECKOUT/clickhouse"
```

After the stop, `ss` should show no listener on port `9000`. After the start, the readiness check should print `ClickHouse is ready`.

After both checks pass, run ClickBench on an otherwise idle machine:

```bash
sudo env BENCH_QUERY_TIMEOUT=300 \
  bash -c 'cd "$1" && exec ./benchmark.sh' bash "$CLICKBENCH_CHECKOUT/clickhouse" \
  2>&1 | tee ~/clickhouse-agent-lab/results/clickbench-full.log
```

The script downloads and loads the Parquet dataset and measures startup. It runs all 43 queries with cold and hot attempts. It finishes with a 600-second concurrent queries per second (QPS) test. 

The command limits each query attempt to five minutes.

For a shorter run, add `BENCH_CONCURRENT_DURATION=60` alongside `BENCH_QUERY_TIMEOUT=300` in the command. This shortens only the final throughput test. The dataset load, startup measurements, and 43-query sweep still run. Record the duration with your QPS result.

Inspect the result lines after the run finishes:

```bash
grep -E '^Load time:|^Data size:|^Startup time:|^Concurrent (QPS|error ratio):|^\[' \
  ~/clickhouse-agent-lab/results/clickbench-full.log
```

The load and startup times are in seconds, and the data size is in bytes. Each query result contains three timings. ClickBench treats the first as the cold run. It uses the faster of the second and third for its hot-run comparison.

Check the full log for `bench: system did not stop within 60s; proceeding anyway`. If this warning appears, the affected cold timings have unverified restart conditions. Confirm that the lifecycle scripts stop and start the managed service cleanly before using cold timings for comparisons.

The summary output is similar to: 

```output
Load time: 39.533
Startup time: 0.661
Data size: 9525908736
Concurrent QPS: 53.088
Concurrent error ratio: 0.000
```
This example output is from a full run that produced all 43 query results without shutdown warnings.

Retain the complete log, system information, ClickHouse version, ClickBench commit, and lifecycle script diff together.

## What you've accomplished and what's next

You've produced a standard ClickBench baseline and preserved enough version and system information to reproduce it. 

Next, you'll return to the agent queries and test how they scale at higher concurrency.
