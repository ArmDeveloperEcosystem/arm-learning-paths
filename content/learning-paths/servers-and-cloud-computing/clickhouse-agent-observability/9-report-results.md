---
title: Interpret and report the results
description: Summarize the agent diagnosis and benchmark evidence with the controls needed for meaningful comparison.
weight: 10
layout: learningpathall
---

## Interpret and report the results

Your report should distinguish application findings from platform measurements. The application finding is that prompt version `v2` increases retrieval latency and timeouts. The platform measurements describe how this ClickHouse version performs on your recorded AGI configuration.

Create a report with four sections:

1. **System configuration:** AGI CPU topology, KVM environment, memory, storage, Ubuntu kernel, and ClickHouse version
2. **Agent diagnosis:** Row count, compression ratio, success rate, and p50, p95, and p99 latency by prompt version
3. **Agent query benchmark:** Per-query thread limit, concurrency, QPS, and client-side latency percentiles
4. **ClickBench baseline:** Repository commit, load time, data size, 43 cold and hot query results, and concurrent QPS

Use this table for the custom workload:

| Concurrency | Threads per query | QPS | p50 latency | p95 latency | p99 latency |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Record value | Record value | Record value | Record value | Record value |
| 2 | Record value | Record value | Record value | Record value | Record value |
| 4 | Record value | Record value | Record value | Record value | Record value |
| 8 | Record value | Record value | Record value | Record value | Record value |

### Make valid comparisons

Compare two systems only when the dataset, queries, ClickHouse version, ClickBench commit, thread controls, and cache methodology match. If you compare different AGI CPU allocations, change only the allocation and keep the storage configuration stable.

Do not claim that one architecture is faster from results collected with different instance sizes, disks, software versions, or benchmark commits. Also avoid treating the synthetic agent workload as a universal AI observability benchmark. It represents the query patterns taught in this Learning Path.

Useful conclusions include:

- The concurrency level that delivers the best throughput before p95 latency grows sharply
- Whether the workload is CPU-bound or storage-bound, supported by system measurements
- The storage reduction ClickHouse achieves for the telemetry schema
- The ClickBench cold and hot query behavior on the recorded AGI configuration

## What you've accomplished

You deployed ClickHouse on an Arm AGI CPU, loaded ten million AI agent events, diagnosed a controlled regression, and measured both application-specific and standardized analytical workloads. You now have a reproducible foundation for testing larger telemetry volumes, alternate schemas, and different AGI resource allocations.
