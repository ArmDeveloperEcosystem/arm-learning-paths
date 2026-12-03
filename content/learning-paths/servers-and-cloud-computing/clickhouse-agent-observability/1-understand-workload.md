---
title: Understand the AI agent workload
description: Review the agent telemetry scenario and the measurements used to identify a performance regression.
weight: 2
layout: learningpathall
---

## Understand the AI agent workload

The example workload represents a customer-support agent that retrieves knowledge, calls business tools, and generates a response. Each completed request produces one event with dimensions and measurements that support operational questions.

The dataset contains these dimensions:

- `agent_name` identifies the workflow that handled the request
- `prompt_version` separates the original `v1` configuration from the changed `v2` configuration
- `model` identifies the model selected by the workflow
- `tool_name` identifies the external operation used by the agent
- `status` records successful requests, timeouts, and errors

It also records input and output tokens, model latency, retrieval latency, tool latency, and total latency. The values are deterministic, so another run with the same row count creates the same performance pattern.

### Follow the investigation story

The first 70% of events use prompt version `v1`. The remaining 30% use `v2`, which represents a deployment that retrieves more context. The generated `v2` events have higher retrieval latency and a higher timeout rate.

Your job is to answer four questions:

1. Did latency and reliability change between prompt versions?
2. Which stage contributes most to the change?
3. Which agents and tools are affected?
4. How does query throughput change as concurrent users increase?

You will use a `MergeTree` table ordered for the common filters in this investigation. Low-cardinality dimensions use `LowCardinality(String)`, while latency and token measurements use unsigned integers.

### Use two benchmark layers

The benchmarks answer different questions. The custom agent workload measures queries that matter to the scenario, including percentile latency, failures, and tool performance. ClickBench supplies a recognized analytical baseline built from nearly 100 million web analytics events and 43 queries.

Keep these results separate. ClickBench provides comparability, while the agent workload provides relevance to the application.

## What you've learned

You now understand the telemetry fields, the intentional `v2` regression, and the purpose of each benchmark. Next, you will capture the AGI system configuration so the results have reproducible context.
