---
title: Analyze AI agent telemetry with ClickHouse on Arm AGI

draft: true
cascade:
  draft: true

description: Deploy ClickHouse on an Arm AGI CPU, investigate an AI agent latency regression, and measure analytical performance.

minutes_to_complete: 90

who_is_this_for: This Learning Path is for developers who want to use ClickHouse for AI agent observability and evaluate its performance on an Arm AGI CPU system.

learning_objectives:
  - Install and validate ClickHouse on an Arm AGI CPU running Ubuntu
  - Model and ingest high-volume AI agent telemetry with a MergeTree table
  - Diagnose an agent latency regression with analytical SQL queries
  - Measure ClickHouse with an agent workload and ClickBench

prerequisites:
  - An Arm AGI CPU system running Ubuntu 24.04 with sudo access and internet connectivity
  - At least 16 GB of RAM and 50 GB of available storage for the agent workload
  - About 500 GB of available storage for the full ClickBench baseline
  - Basic familiarity with Linux commands and SQL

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

AI agents produce traces with model calls, retrieval operations, tool calls, token counts, errors, and latency measurements. These event streams are a good match for ClickHouse because they combine continuous ingestion with analytical queries over high-cardinality data.

You will deploy ClickHouse on an Arm AGI CPU system and load a deterministic dataset that represents a customer-support agent. A simulated prompt update introduces slower retrieval and more timeouts. You will find the regression with SQL, then measure the database with two complementary benchmarks.

- An agent-specific workload driven by `clickhouse-benchmark`
- The standard ClickBench web analytics workload

The benchmark pages ask you to record the AGI hardware, software version, thread settings, and workload size. This context keeps results reproducible and prevents conclusions based on unlike systems.
