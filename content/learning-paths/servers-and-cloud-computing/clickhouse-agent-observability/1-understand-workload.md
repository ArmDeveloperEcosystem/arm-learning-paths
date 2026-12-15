---
title: Understand the AI agent workload
description: Review the agent telemetry scenario and the measurements used to identify a performance regression.
weight: 2
layout: learningpathall
---

ClickHouse is an open-source database designed for analytics and observability. It stores data by column, so a query can read just the fields it needs to calculate metrics such as latency percentiles or error rates across millions of events.

### Investigate a simulated prompt rollout

This workload simulates a customer-support agent answering refund questions. For each request, the agent looks up the refund policy, may use a tool to check the customer's order, and uses a model to compose a reply. The workload represents a rollout in which an updated prompt asks the agent to retrieve more context before answering. After the rollout, responses take longer and more requests time out. You'll use the telemetry to identify which stage contributed most to the slowdown.

In this Learning Path, SQL in ClickHouse generates telemetry for that scenario. Each row represents one simulated request and contains measurements such as latency, token counts, and status. The generator labels 70% of requests `v1` for the baseline prompt and 30% `v2` for the updated prompt. These labels let you compare the two groups in SQL. The generated values simulate the agent's activity and outcomes.

### Read the telemetry fields

The dataset contains these dimensions:

- `agent_name` identifies the workflow that handled the request
- `prompt_version` identifies the prompt used for the simulated request
- `model` identifies the model selected by the workflow
- `tool_name` identifies the external operation used by the agent
- `status` records successful requests, timeouts, and errors

It also records input and output tokens, model latency, retrieval latency, tool latency, and total latency. The values are deterministic, so another run with the same row count creates the same performance pattern.

### Decide what to measure

Your job is to answer four questions:

1. Did latency and reliability change between prompt versions?
2. Which stage contributes most to the change?
3. Which agents and tools are affected?
4. How does query throughput change as concurrent users increase?

You will use a `MergeTree` table ordered for the common filters in this investigation. Low-cardinality dimensions use `LowCardinality(String)`, while latency and token measurements use unsigned integers.

### Use two benchmark layers

The benchmarks answer different questions. The custom workload measures how quickly ClickHouse runs queries about agent latency, failures, and tool performance. ClickBench supplies a recognized analytical baseline built from nearly 100 million web analytics events and 43 queries.

Keep these results separate. ClickBench provides comparability, while the agent workload provides relevance to the application.

## What you've learned

The lab uses synthetic support requests to represent two prompt versions. You'll compare the baseline (`v1`) with the simulated update (`v2`) to see which stage slowed down and how failures changed.

The agent query benchmark measures how quickly ClickHouse runs queries on the telemetry. ClickBench measures a separate web analytics workload that you can compare with other ClickBench runs.

Next, record your Arm AGI system configuration so you can reproduce and compare your benchmark results.
