---
title: Analyze AI agent telemetry with ClickHouse on Arm AGI CPU

description: Deploy ClickHouse on an Arm AGI CPU, investigate an AI agent latency regression, and measure analytical performance.

minutes_to_complete: 90

who_is_this_for: This Learning Path is for developers who want to use ClickHouse for AI agent observability and evaluate its performance on an Arm AGI CPU system.

learning_objectives:
  - Install and validate ClickHouse on an Arm AGI CPU running Ubuntu.
  - Model and ingest high-volume AI agent telemetry with a MergeTree table.
  - Diagnose an agent latency regression with analytical SQL queries.
  - Measure ClickHouse with an agent workload and ClickBench.

prerequisites:
  - An Arm AGI CPU system running Ubuntu 24.04 with sudo access and internet connectivity
  - At least 16 GB of RAM and 50 GB of available storage for the agent workload
  - About 500 GB of available storage for the full ClickBench baseline
  - Basic familiarity with Linux commands and SQL

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-16T18:11:13Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-4.1-mini
  prompt_template: summary-faq-v3
  source_hash: e80750494ef7d6e415f6ed525b4dabf800b7d5174d42c63fcd9d9444036cfb6f
  summary_generated_at: '2026-12-16T18:11:13Z'
  summary_source_hash: e80750494ef7d6e415f6ed525b4dabf800b7d5174d42c63fcd9d9444036cfb6f
  faq_generated_at: '2026-12-16T18:11:13Z'
  faq_source_hash: e80750494ef7d6e415f6ed525b4dabf800b7d5174d42c63fcd9d9444036cfb6f
  summary: >-
    You'll use ClickHouse on Arm AGI to investigate an AI agent latency regression and measure
    query performance. After recording your system configuration, you'll install ClickHouse,
    create a telemetry schema, and load synthetic events. You'll compare prompt versions to
    trace slower responses and timeouts. Then, you'll run agent-query benchmarks and
    ClickBench separately before choosing concurrency within your latency budget and checking
    CPU or storage pressure.
  faqs:
  - question: Why are timeouts concentrated in vector search?
    answer: >-
      You see this pattern because the synthetic generator assigns every `v2` timeout to a
      `vector-search` request. You get 150,000 timeouts among 750,000 `v2` `vector-search`
      requests, giving a 20% timeout rate for that group. You're investigating a pattern built
      into the dataset.
  - question: How does agent latency differ from benchmark query latency?
    answer: >-
      You calculate agent latency percentiles from the synthetic values stored in
      `total_latency_ms`. With `clickhouse-benchmark`, you measure the client-side round-trip
      time of SQL queries over those events. You convert benchmark latency from seconds to
      milliseconds before recording your results.
  - question: Why keep the agent benchmark and ClickBench results separate?
    answer: >-
      You use the agent benchmark to measure queries about agent latency, failures, and tool
      performance. With ClickBench, you measure a separate web analytics workload of nearly
      100 million events and 43 queries. You shouldn't compare warm agent-query results
      directly with ClickBench cold-query timings because you use different queries, cache
      controls, and reporting methods.
  - question: How should I choose a query concurrency level?
    answer: >-
      Choose your p95 latency budget before comparing results. Among the levels that meet your
      budget in every trial and complete without errors, select the level with the highest
      median queries per second across the three trials. If you see differences smaller than
      the variation across trials, repeat those levels for longer before choosing.
  - question: Does ingestion timing show ClickHouse server memory use?
    answer: >-
      You capture the peak memory of the client process with GNU `time`, so you don't measure
      server memory use. You record the query time reported by ClickHouse Client separately
      from the wall-clock time for the entire client invocation. This includes startup and
      connection setup.
# END generated_summary_faq

author: Pareena Verma

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
platforms:
  - Arm AGI CPU
subjects: Databases
armips:
  - Neoverse
tools_software_languages:
  - ClickHouse
  - ClickBench
  - SQL
operatingsystems:
  - Linux

test_maintenance: false

further_reading:
  - resource:
      title: Measure performance of ClickHouse on Arm servers
      link: /learning-paths/servers-and-cloud-computing/clickhouse/
      type: learningpath
  - resource:
      title: Install ClickHouse
      link: https://clickhouse.com/docs/install
      type: documentation
  - resource:
      title: ClickHouse observability use case
      link: https://clickhouse.com/use-cases/observability
      type: documentation
  - resource:
      title: ClickHouse benchmark utility
      link: https://clickhouse.com/docs/concepts/features/tools-and-utilities/clickhouse-benchmark
      type: documentation
  - resource:
      title: clickhouse-benchmark source code
      link: https://github.com/ClickHouse/ClickHouse/tree/master/programs/benchmark
      type: documentation
  - resource:
      title: ClickBench source repository
      link: https://github.com/ClickHouse/ClickBench
      type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---

AI agents produce traces with model calls, retrieval operations, and tool calls. These traces also record token counts, errors, and latency measurements. These event streams are a good match for ClickHouse because they combine continuous ingestion with analytical queries over high-cardinality data.

You'll deploy ClickHouse on an Arm AGI CPU system and load a deterministic dataset that represents a customer-support agent. A simulated prompt update introduces slower retrieval and more timeouts. You'll find the regression with SQL, then measure the database with two complementary benchmarks:

- An agent-specific workload driven by `clickhouse-benchmark`
- The standard ClickBench web analytics workload

The benchmark pages ask you to record the AGI hardware, software version, thread settings, and workload size. This context keeps results reproducible and prevents conclusions based on unlike systems.
