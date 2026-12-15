---
title: Interpret CPU usage and isolation
description: Read workload CPU samples accurately and identify what the sandbox and validation boundaries do and do not establish.
weight: 7
layout: learningpathall
---

## Read workload CPU usage

The dashboard presents manager, backend, frontend, and QA workload measurements. These aren't four separate virtual machine (VM) measurements. The three engineer workloads share one C4A VM, while the manager runs on N4A.

A core measurement is CPU time consumed over the sample interval. For example, consider a workload with a measurement of 3.37 cores. In this scenario, the workload consumed CPU time at the same average rate as 3.37 fully occupied vCPUs during that interval.

The engineer percentage uses the combined Pod CPU limit, 6.5 CPUs:

```text
CPU percentage = measured workload cores / 6.5 × 100
3.37 cores / 6.5 × 100 = approximately 51.8%
```

The denominator includes a 6-CPU model-server limit and a 0.5-CPU worker-service limit. It isn't the 16-vCPU machine size and isn't the 4.25-CPU scheduling request.

The inference server is configured with four threads. Four busy inference threads correspond to about 61.5% of the combined 6.5-CPU Pod limit. More quota doesn't automatically create more threads or make token generation scale linearly.

A lower frontend percentage doesn't imply that its model is remote or absent. Its constrained fragment task can finish sooner, while model loading, prompt processing, token generation, and waiting create different CPU patterns. Memory bandwidth, sampling windows, and contention also affect utilization. Inspect the stage and timestamps with the measurement.

For example, 3.9 sampled cores against a 6.5-CPU limit produces 60%. That is 60% of the configured agent limit, not 60% of the shared 16-vCPU VM. A CPU limit is a ceiling, not a reservation. The three 6.5-CPU limits don't create 19.5 vCPUs on the 16-vCPU node.

The following table includes the different reported values and their significance:

| Value | Significance |
| --- | --- |
| VM vCPUs | Virtual CPU capacity that's provisioned for the node, with some reserved for system workloads |
| Pod CPU request | CPU capacity that Kubernetes uses when placing the Pod, not dedicated cores |
| Pod CPU limit | Sum of the configured CPU limits across the workload containers of this Pod |
| Inference threads | Configured CPU worker parallelism for llama.cpp |
| Sampled cores | Observed CPU consumption averaged over a time interval |
| CPU percentage | Sampled cores divided by the declared workload limit, multiplied by 100 |

Use the current metrics endpoint to compare idle and active CPU use. Run the command with the dashboard idle, then again while the dashboard shows a local worker generating code or tests:

```bash
curl --fail --silent --show-error \
  http://127.0.0.1:8090/api/metrics/current | python3 -m json.tool
```

If your run has already finished, use its saved `review-evidence/metrics.json` to inspect the run without submitting another request.

Run-specific history remains a record of that run after it finishes. Refreshing the browser doesn't rerun the models. Check the source and sample time when inspecting the run. A missing or stale sample shouldn't be interpreted as current utilization.

## Identify the isolation and test boundaries

Workers and validation run under gVisor, as non-root users, with dropped capabilities and a read-only container root filesystem. Writable temporary volumes are limited. Worker sandboxes don't receive Kubernetes service-account tokens, and NetworkPolicies restrict their network access.

The manager handles generated source as data. The separate validator runs it with bounded subprocess and test controls. Protected acceptance checks aren't supplied by the model, so a worker can't pass by rewriting those expected results.

These measures reduce exposure to generated code. 

{{% notice Note %}}
The storefront application has one active workflow and no production user authentication layer. For production workloads, you'll need to implement additional security measures.
{{% /notice %}}

## Record the run results

Save the following information with your run:

- Node placement
- Image digests
- Model checksum
- Inference settings
- Policy
- Tests
- Sample timestamps

When the Learning Path was validated, the run completed in 147.89 seconds. The duration of your run might vary. 

## What you've accomplished and what's next

You've now traced a request through local CPU inference, independent checks, and an updated application. 

Next, you'll learn how to remove the Learning Path resources when you finish collecting evidence.
