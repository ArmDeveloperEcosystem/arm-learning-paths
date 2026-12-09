---
title: Choose a concurrency level and report the results
description: Use throughput and p95 latency to choose a concurrency level, then check for CPU or storage pressure.
weight: 10
layout: learningpathall
---

## Interpret and report the results

The earlier agent benchmark showed that adding clients can raise throughput without increasing tail latency. Extend the sweep to see where that trade-off changes, then measure CPU and storage activity around that point.

### Experiment 1: Find the best throughput within a latency budget

Use the same four queries and the same per-query thread limit as the earlier agent benchmark. ClickBench can leave the service stopped, so start it before returning to the agent workload. Run the commands in Bash on an otherwise idle system.

```bash
sudo systemctl start clickhouse-server
LAB_DIR=~/clickhouse-agent-lab
AGENT_QUERY_THREADS=$(awk '/^Threads per query:/ {print $NF}' \
  "$LAB_DIR/results/agent-benchmark-controls.txt")

agent_benchmark() (
  set -o pipefail
  clickhouse-benchmark \
    --database agent_observability \
    --concurrency "$1" --timelimit "$2" --delay 0 \
    --per-query --client-side-time --max_threads "$AGENT_QUERY_THREADS" \
    < "$LAB_DIR/sql/agent-queries.tsv" 2>&1 | tee "$3"
)
```

Run a warm-up pass, then run three 15-second trials at each level. The benchmark cycles through the four queries in file order to keep the mix similar across runs. Each client waits for its current query to finish before sending the next one. This models a fixed pool of active clients. The arrival rate changes with query response time. [ClickHouse benchmark documentation](https://clickhouse.com/docs/concepts/features/tools-and-utilities/clickhouse-benchmark#open-loop-mode)

```bash
agent_benchmark 4 10 "$LAB_DIR/results/agent-sweep-warmup.txt" &&
for clients in 1 2 4 8 16 32; do
  for trial in 1 2 3; do
    agent_benchmark "$clients" 15 "$LAB_DIR/results/agent-sweep-${clients}-${trial}.txt" \
      || break 2
  done
done
```

For each level, record the median QPS and median of the three client-side p95 measurements from the aggregate summaries. The benchmark reports latency in seconds. Multiply by 1,000 to report milliseconds. This p95 measures the round-trip time of the SQL queries across the four-query mix. The percentiles you calculated from `total_latency_ms` earlier describe the synthetic agent events stored in the table. Check the benchmark's per-query error counts and keep failed trials visible in your notes.

Choose a p95 budget that fits your workload before comparing results. Among the tested levels that meet the budget in every trial and complete without errors, pick the one with the highest median QPS. Compare adjacent concurrency levels to see how much extra throughput each step buys and what happens to p95. If the differences are small relative to the variation across trials, repeat those levels for longer before choosing.

- **Throughput rises and p95 stays stable or falls.** More clients are getting useful work done within the same latency budget.
- **Throughput gains shrink and p95 rises.** Additional clients still add throughput, at the cost of slower responses for the queries in the tail. Test a level between those two points and check whether the change repeats across trials.
- **Throughput levels off or falls while p95 keeps rising.** Extra concurrency is hurting response time with little or no throughput benefit. Use a lower level that meets your latency budget. If the sweep never reaches this pattern, report the best level you observed and the range you tested.

The following AGI results show how to read the pattern. The table excludes the warm-up, and all measured trials completed without query errors. Use the executed query count, QPS, and latency from the time-limited run summaries. The progress percentage can exceed 100% because the benchmark repeats the four-query input.

| Concurrent clients | Median QPS | Median client-side p95 (ms) |
| ---: | ---: | ---: |
| 1 | 27.563 | 52 |
| 2 | 57.490 | 57 |
| 4 | 125.279 | 51 |
| 8 | 356.244 | 38 |
| 16 | 971.377 | 25 |
| 32 | 1,260.886 | 37 |

In this example, doubling concurrency at the top of the sweep produced a smaller throughput gain than the previous step, and p95 rose. That gives you a range to investigate. The higher level can suit a throughput-focused workload with room in its latency budget. The lower level can suit a workload that needs tighter tail latency. Check CPU and storage activity before attributing the change to either resource.

### Experiment 2: Check what limits the workload

Profile the two concurrency levels on either side of the change you saw in Experiment 1. If p95 starts rising as the gains in throughput shrink, compare the last level before that change with the first level after it. If your sweep shows no clear change, compare a low level with the highest level you tested and describe the result over that range.

Keep the dataset warm and hold the query mix and thread limit fixed. Install `sysstat` for `mpstat` and `iostat`, and identify the filesystem that holds the ClickHouse data.

```bash
sudo apt-get install -y sysstat
sudo findmnt -T /var/lib/clickhouse -o SOURCE,TARGET,FSTYPE
```

Set the lower and higher concurrency levels from your sweep. The AGI example uses 16 and 32 clients. Warm up the workload, then run the two 30-second profiles back to back. The samplers record CPU and block-device activity once per second.

```bash
PROFILE_LOW_CLIENTS=16
PROFILE_HIGH_CLIENTS=32
agent_benchmark 4 10 "$LAB_DIR/results/agent-bend-warmup.txt" &&
for clients in "$PROFILE_LOW_CLIENTS" "$PROFILE_HIGH_CLIENTS"; do
  (
    prefix="$LAB_DIR/results/agent-bend-${clients}"
    mpstat -P ALL 1 > "${prefix}-cpu.txt" &
    cpu_sampler=$!
    iostat -x -y -t 1 > "${prefix}-disk.txt" &
    disk_sampler=$!
    trap 'kill "$cpu_sampler" "$disk_sampler" 2>/dev/null || true; wait' EXIT
    agent_benchmark "$clients" 30 "${prefix}-benchmark.txt"
  ) || break
done
```

First, confirm that the QPS and p95 pattern from the sweep repeats. Then compare the middle of each measurement window, when the workload is running steadily. Start with the `all` row for each interval in `mpstat` to compare overall CPU headroom (`%idle`), and check the per-CPU rows for busy subsets. In `iostat`, use the device or volume backing the ClickHouse filesystem. The benchmark's `MiB/s` describes how much data ClickHouse processes. Use `iostat` to see how much actually comes from the block device.

- **Evidence of CPU pressure.** Throughput gains shrink and p95 rises as CPU idle time falls, while device reads stay light. Check whether that holds across the measurement window. `mpstat` measures the whole host, including the benchmark client and background processes.
- **Evidence of storage pressure.** Throughput gains shrink or p95 rises while the data device is handling sustained reads and both read latency (`r_await`) and average queue depth (`aqu-sz`) grow. Compare this with CPU activity. Device `%util` alone is insufficient to diagnose saturation on parallel devices such as NVMe.
- **Inconclusive.** If both resources look lightly loaded or both show pressure, report the measurements and leave the bottleneck open. A warm run with little device I/O tells you about this workload under warm-cache conditions.

In the AGI example, throughput continued to grow and p95 rose at the higher level. Average CPU idle time fell from about 17% to 8%, while physical read traffic on the data device stayed negligible at both levels. That combination points to growing CPU pressure in this warm workload. The sweep still showed throughput gains, so the measurements leave the saturation point open.

If you see similar CPU pressure, try a lower `max_threads` in the benchmark at the same client count. This setting caps parallelism within a query. A lower cap can leave room for more concurrent queries, but it can also slow individual scans. Keep the query mix and cache conditions fixed, and compare QPS, p95, and per-query timings before choosing a limit. [ClickHouse concurrency tuning guidance](https://clickhouse.com/resources/engineering/high-concurrency-sizing-user-analytics#max_threads-control-per-query-parallelism)

### Report what you learned

Record the instance, CPU count, memory, storage, kernel, ClickHouse version, dataset size, query mix, and thread limit. State your fastest level within the p95 budget and quote the CPU and device measurements behind your bottleneck assessment. Keep this separate from the synthetic `v1` versus `v2` diagnosis and from the ClickBench baseline. For ClickBench, retain the commit, lifecycle script diff, cold and hot timings, and concurrency duration with the log.

## What you've accomplished

You measured how the agent workload scales with concurrency and used CPU and storage measurements to decide what to investigate next on your AGI system.
