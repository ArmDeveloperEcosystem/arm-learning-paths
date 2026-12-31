---
title: Use the Arm MCP Server to optimize .NET performance
description: Use an AI agent and Arm MCP Server documentation to plan and test .NET optimizations on an Azure Cobalt virtual machine.
weight: 7

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Optimize with the Arm MCP Server

After recording your baseline, ask your agent to search Arm documentation with `knowledge_base_search`. The agent inspects the application and runs benchmarks in your environment. Use your benchmark artifacts to verify improvements.

If you're new to this toolchain, see the [Arm MCP Server Learning Path](/learning-paths/servers-and-cloud-computing/arm-mcp-server/) for setup and core usage patterns.

### Identify endpoints likely to benefit most

Ask the agent to analyze your application routes and classify optimization candidates by CPU intensity, serialization cost, synchronization, and cache behavior.

Prompt template:

```text
Analyze this .NET application for Arm optimization opportunities.
Use knowledge_base_search to find relevant Arm guidance and cite your sources.
Identify endpoints most likely to benefit from Arm tuning.
Rank them by expected impact and explain why.
```

The output should include a ranked endpoint list, bottleneck hypotheses per endpoint, and an instrumentation plan to validate the hypotheses.

### Generate and run a targeted endpoint test suite

Ask the agent to extend the manual endpoint tester or build a repeatable suite that exercises the ranked endpoints and emits machine-readable output. Keep the same command-line controls used earlier: base URL, concurrency, iterations, and JSON output path.

Prompt template:

```text
Create a reproducible endpoint benchmark suite for these routes.
Use concurrency, iterations, and JSON output.
Include pass/fail checks for HTTP behavior and error rate.
```

The suite should produce per-endpoint latency percentiles, a throughput summary, and error counts. It should also produce before and after comparison artifacts, and the exact route list and request method for each endpoint.

### Plan and implement Arm optimizations on Azure Cobalt

Ask the agent to create an execution plan, apply changes, run tests, and report deltas.

Prompt template:

```text
On this Ubuntu Neoverse (Azure Cobalt) instance:
1) establish baseline,
2) apply Arm-focused .NET runtime and deployment optimizations,
3) rerun tests,
4) report statistically meaningful deltas and risks.
```

Typical optimization actions include:

- Runtime settings (`DOTNET_TieredPGO`, `DOTNET_ReadyToRun`, thread pool tuning, and spin-wait experiments)
- Container/runtime configuration cleanup
- Architecture-conditional deployment settings
- Repeated measurement loops with fixed workload parameters and fixed endpoint order

### Practical guardrails

Implement the following guardrails when using the Arm MCP Server for optimization:

- Keep manual baseline artifacts as source of truth.
- Require raw output files for every claim.
- Ask the agent to separate observed facts from inferred explanations.
- Re-run on production-like traffic before release.

## What you've learned

You've learned how to use the Arm MCP Server to optimize a .NET nopCommerce application migrated to Arm. 

You can use the workflows in this Learning Path as a template for your own applications, then validate with your production-like traffic profile before rollout.
