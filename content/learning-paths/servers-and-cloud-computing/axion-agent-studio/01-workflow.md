---
title: Understand the agentic storefront workflow
description: Map the manager, local model workers, validator, and shop to their Arm VM and sandbox boundaries.
weight: 2
layout: learningpathall
---

## How you'll extend an agentic storefront

You'll deploy Axion Agent Studio on an existing Google Kubernetes Engine (GKE) cluster with nodes that are powered by Google Axion. The sample app gives you a dashboard and a working storefront, catalog, and checkout. From the dashboard, you'll ask the agents to add the following perks at checkout:

- A 15% discount for baskets that are worth $80 or more
- Free shipping for baskets that are worth $120 or more

You'll compare the original and updated checkout as you change basket quantities.

Hosted Gemini plans the change. Three Gemma workers running locally on Axion CPUs generate the pricing code, checkout updates, and tests. A separate validator checks the result before the dashboard enables the updated preview. You'll also verify where each workload runs and inspect its CPU usage.

This workflow builds on [Run agent-generated Python in GKE Agent Sandbox on Google Axion](/learning-paths/servers-and-cloud-computing/gke-agent-sandbox/). 

## Follow the request from plan to preview

GKE schedules the workloads, and Agent Sandbox manages the isolated worker environments. The manager agent provides each worker with the relevant source files and instructions for its role.

![Technical deployment diagram showing hosted Gemini outside GKE, an N4A manager, three separate Gemma sandbox Pods sharing one C4A VM, and an N4A validator. The manager coordinates all service calls and enables the shop only after validation passes.#center](images/architecture-technical.svg "Deployment boundaries and numbered workflow stages. VM capacity is distinct from Pod requests and limits.")

To view the diagram in greater detail in a new tab, you can select one of the following links:

- <a href="../images/architecture-technical.svg" target="_blank" rel="noopener">Full-size architecture diagram (SVG)</a>
- <a href="../images/architecture-technical.webp" target="_blank" rel="noopener">High-resolution architecture diagram (WebP)</a>

The workflow steps occur in the following order:

1. The agent manager calls hosted Gemini through Vertex AI to extract a supported policy and a plan for three roles.
2. The backend engineer and frontend engineer workers run concurrently. Each worker calls its own local Gemma server. The backend produces `pricing.py`. The frontend produces four constrained fragments that the worker assembles into the existing `checkout.html`.
3. The manager combines the non-overlapping files. The quality assurance (QA) engineer worker then generates `qa_tests.py` against this combined candidate.
4. The validator runs protected pricing checks and the agent-written tests in a separate gVisor sandbox. The manager can request one bounded repair round if validation fails.
5. After the checks pass, the manager agent requests a hosted Gemini summary. It then enables the updated shop. If the summary is unavailable, a passed validation still permits the preview. The deterministic checks control the preview gate.

The agent manager serves the dashboard and checkout HTML. For a validated basket, it forwards the quote request to the validator. The validator runs the accepted pricing code. Each run creates candidate files and a preview URL.

## Separate the infrastructure layers

A virtual machine (VM) is a GKE worker node with CPU and memory. A Pod is a Kubernetes workload that's scheduled onto a node. Here, a Sandbox resource manages the lifecycle of a worker Pod. The Pod selects the gVisor runtime to isolate execution. The sandbox uses its underlying VM CPU.

Each engineer worker Pod contains a worker HTTP service and a `llama-server` process. The model endpoint listens on Pod loopback. The agent manager calls the worker service, which sends inference requests to that local endpoint. All three roles use the same model weights with different instructions and output contracts:

| Workload | Recorded VM placement | What runs there |
| --- | --- | --- |
| Manager, dashboard, and shop serving | One `n4a-standard-2` regular node | Python coordination, API calls, status, HTML serving |
| Backend, frontend, and QA workers | One shared `c4a-standard-16` sandbox node | Three local Gemma servers and worker services |
| Independent validator | One `n4a-standard-8` sandbox node | Protected checks, generated tests, accepted pricing code |
| GKE system workloads | One `c4a-standard-2` regular node | Cluster support workloads |

The environment has four VMs with 28 vCPUs in total. The three engineer workers share one 16-vCPU VM. The GKE control plane is managed separately.

C4A hosts the generation work in this arrangement. N4A hosts coordination and validation. 

## Identify what the Arm CPUs do

The VMs that are powered by Axion CPUs run local model inference, coordination, file assembly, tests, and shop serving. Hosted Gemini inference runs outside these VMs. The app uses no GPU for the local Gemma workers. Their llama.cpp arguments include `--n-gpu-layers 0`.

The application restricts the task to percentage discounts, subtotal thresholds, shipping charges, and the existing checkout display. Login, payments, database migrations, new quote fields, and arbitrary UI redesigns are outside this contract. That boundary makes the generated result practical to verify.

## What you've learned and what's next

You've learned to distinguish hosted planning from local inference and map each workload to its VM and isolation boundary. 

Next, you'll verify that your environment provides those resources and the required Sandbox API.
