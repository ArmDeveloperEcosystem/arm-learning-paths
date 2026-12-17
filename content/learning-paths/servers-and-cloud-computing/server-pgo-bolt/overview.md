---
title: Understand the ThinLTO, PGO, and BOLT optimization workflow
description: Review how ThinLTO, IR-PGO, CSIR-PGO, and LLVM BOLT with BRBE work together to optimize server binaries on Arm AGI CPU.
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Compiler and post-link optimizations for servers

Large application binaries such as NGINX and PostgreSQL spend significant time in the CPU front end. Deep call graphs, large code footprints, and frequent branches put pressure on the instruction cache and branch predictor. Standard `-O2` or `-O3` builds optimize each compilation unit without knowing which paths are most used at runtime.

You might be able to improve performance on Arm servers by layering link-time optimization, profile-guided optimization (PGO), and post-link binary layout optimization. ThinLTO optimizes across compilation units at link time. PGO and Binary Optimization and Layout Tool (BOLT) then use runtime profiles to guide further optimizations. You can measure what each stage adds by running the same workload on each build.

## Optimization stages

You'll build four binaries from the same source tree and benchmark them under identical conditions.

The first build is a ThinLTO baseline using `-flto=thin` for cross-module inlining and dead-code elimination at link time. You'll also pass `--emit-relocs` and `--build-id` so that LLVM BOLT can rewrite the linked binary later.

Next, you'll add Intermediate Representation Profile-Guided Optimization (IR-PGO), which inserts counters into LLVM IR before optimization passes run. You'll train the instrumented binary on your workload, merge the collected profiles, and rebuild so that Clang prioritizes hot paths.

Context-sensitive IR-PGO (CSIR-PGO) adds a second instrumentation pass after inlining. Merging both profiles lets Clang distinguish how a function behaves at different call sites and refine its optimization decisions.

Finally, LLVM BOLT optimizes the linked binary after Clang finishes. Using hardware branch profiles collected with Linux Perf and the Arm Branch Record Buffer Extension (BRBE), BOLT reorders hot functions and basic blocks. It splits cold code out of the hot path.

## Example NGINX and PostgreSQL workloads

You'll primarily use NGINX with a fixed plain-text HTTP response and the `hey` load generator. Serving a fixed response from memory over the loopback interface reduces the impact of disk I/O and external network traffic. This makes it easier to compare the four builds.

After comparing all four NGINX builds, you can optionally apply the same four-stage workflow to PostgreSQL using `pgbench`. This highlights the small build and profiling adjustments that are needed for multi-process servers that fork a backend per client connection.

## What you've learned and what's next

You've seen how ThinLTO, IR-PGO, CSIR-PGO, and LLVM BOLT with BRBE build on one another to improve code layout on Arm AGI CPU. You've learned how the NGINX and optional PostgreSQL benchmarks isolate the impact of each optimization stage.

Next, you'll verify your Arm Linux toolchain, confirm BRBE branch sampling works, and download the NGINX source.
