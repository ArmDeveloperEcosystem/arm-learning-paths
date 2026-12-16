---
title: Understand the AI agent workload
description: Review the agent telemetry scenario and the measurements used to identify a performance regression.
weight: 2
layout: learningpathall
---

## What ClickHouse is

ClickHouse is an open-source database that's designed for analytics and observability. It stores data by column, so a query can read just the fields that it needs to calculate metrics across millions of events. These metrics include latency percentiles and error rates. 

## Understand the simulated prompt rollout implementation

You'll simulate a customer-support agent answering refund questions. For each request, the agent looks up the refund policy. It might use a tool to check the customer order. It then uses a model to compose a reply. The workload represents a rollout in which an updated prompt asks the agent to retrieve more context before answering. After the rollout, responses take longer and more requests time out. You'll use the telemetry to identify which stage contributed most to the slowdown.

SQL in ClickHouse generates telemetry for that scenario. Each row represents one simulated request and contains measurements such as latency, token counts, and status. The generator labels 70% of requests `v1` for the baseline prompt and 30% `v2` for the updated prompt. These labels let you compare the two groups in SQL to see which stage slowed down and how failures changed. The generated values simulate the activity and outcomes of the agent.

## Review the telemetry fields

The dataset contains the following dimensions:

- `agent_name` identifies the workflow that handled the request.
- `prompt_version` identifies the prompt used for the simulated request.
- `model` identifies the model that's selected by the workflow.
- `tool_name` identifies the external operation that's used by the agent.
- `status` records successful requests, timeouts, and errors.

It also records input and output tokens, as well as model, retrieval, tool, and total latency. The values are deterministic, so another run with the same row count creates the same performance pattern.

## What you'll measure to analyze prompt rollout

You'll capture measurements to answer the following questions:

- Did latency and reliability change between prompt versions?
- Which stage contributes most to the change?
- Which agents and tools are affected?
- How does query throughput change as concurrent users increase?

You'll use a `MergeTree` table that's ordered for the common filters in this investigation. Low-cardinality dimensions use `LowCardinality(String)`, while latency and token measurements use unsigned integers.

You'll also use the following two benchmarks that answer different questions:

- A custom agent-specific workload that's driven by `clickhouse-benchmark`
- A standard ClickBench web analytics workload

The custom workload benchmark measures how quickly ClickHouse runs queries about agent latency, failures, and tool performance. ClickBench supplies a recognized analytical baseline that's built from nearly 100 million web analytics events and 43 queries.

Keep these results separate. ClickBench provides comparability, while the agent workload provides relevance to the application.

## What you've learned and what's next

You've learned about ClickHouse and the simulated prompt rollout that you'll implement.

Next, you'll record your Arm AGI system configuration so that you can reproduce and compare your benchmark results.