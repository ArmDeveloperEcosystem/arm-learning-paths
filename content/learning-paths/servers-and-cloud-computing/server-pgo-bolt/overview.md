---
title: Understand the ThinLTO, PGO, and BOLT optimization workflow
description: Review how ThinLTO, IR-PGO, CSIR-PGO, and LLVM BOLT with BRBE work together to optimize server binaries on Arm AGI CPU.
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Compiler and post-link optimizations for servers

Large application binaries such as NGINX and PostgreSQL spend significant time in the CPU front end. Deep call graphs, large code footprints, and frequent branches put pressure on the instruction cache and branch predictor. Standard `-O2` or `-O3` builds optimize each compilation unit without knowing which paths are most used at runtime.

You may be able to improve performance on Arm servers by layering link-time optimization, profile-guided optimization (PGO), and post-link binary layout optimization. ThinLTO optimizes across compilation units at link time. PGO and BOLT then use runtime profiles to guide further optimizations. You can measure what each stage adds by running the same workload on each build.

## Optimization stages

You'll build four binaries from the same source tree and benchmark them under identical conditions.

The first build is a ThinLTO baseline using `-flto=thin` for cross-module inlining and dead-code elimination at link time. You also pass `--emit-relocs` and `--build-id` so LLVM BOLT can rewrite the linked binary later.

Next, you add Intermediate Representation Profile-Guided Optimization (IR-PGO), which inserts counters into LLVM IR before optimization passes run. You train the instrumented binary on your workload, merge the collected profiles, and rebuild so Clang prioritizes hot paths.

Context-Sensitive IR-PGO (CSIR-PGO) adds a second instrumentation pass after inlining. Merging both profiles lets Clang distinguish how a function behaves at different call sites and refine its optimization decisions.

Finally, LLVM BOLT (Binary Optimization and Layout Tool) optimizes the linked binary after Clang finishes. Using hardware branch profiles collected with Linux Perf and the Arm Branch Record Buffer Extension (BRBE), BOLT reorders hot functions and basic blocks and splits cold code out of the hot path.

## Example workloads: NGINX and PostgreSQL

The main walkthrough uses NGINX with a fixed plain-text HTTP response and the `hey` load generator. Serving a fixed response from memory over the loopback interface reduces the impact of disk I/O and external network traffic, making it easier to compare the four builds.

After comparing all four NGINX builds, an optional section applies the same four-stage workflow to PostgreSQL using `pgbench`. It highlights the small build and profiling adjustments needed for multi-process servers that fork a backend per client connection.

## What you've learned and what's next

You've seen how ThinLTO, IR-PGO, CSIR-PGO, and LLVM BOLT with BRBE build on one another to improve code layout on Arm AGI CPU, and how the NGINX and optional PostgreSQL benchmarks isolate each stage's impact.

Next, you'll verify your Arm Linux toolchain, confirm BRBE branch sampling works, and download the NGINX source.
