---
title: Optimize server workloads with LLVM PGO and BOLT on Arm AGI CPU

description: Build and optimize NGINX (and optionally PostgreSQL) on Arm AGI CPU with ThinLTO, PGO, and LLVM BOLT using BRBE, then benchmark each stage.

minutes_to_complete: 90

who_is_this_for: This is an advanced topic for developers and performance engineers who build server software from source and want to measure the impact of compiler and post-link optimizations on Arm Linux using NGINX and PostgreSQL as example workloads.

learning_objectives:
    - Build a ThinLTO baseline and measure its throughput with a repeatable workload.
    - Collect and inspect Intermediate Representation Profile-Guided Optimization (IR-PGO) and context-sensitive IR-PGO (CSIR-PGO) profiles, then use them to rebuild the application.
    - Record a branch profile with Linux Perf and use LLVM BOLT to optimize the linked binary.
    - Verify that each build serves the workload correctly and compare throughput across the optimization stages.

prerequisites:
    - An Arm AGI CPU system running Ubuntu 26.04 with Arm Branch Record Buffer Extension (BRBE) support enabled
    - Permission to add the LLVM APT repository and install LLVM 23 
    - The [Linux Perf](/install-guides/perf/) tool with permission to record user-space branch samples

author:
    - Pavel Iliin
    - Jason Andrews

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Advanced
subjects: Performance and Architecture
platforms:
    - Arm AGI CPU
armips:
    - Neoverse
tools_software_languages:
    - Clang
    - LLVM
    - PGO
    - BOLT
    - perf
    - NGINX
    - PostgreSQL

operatingsystems:
    - Linux

further_reading:
    - resource:
        title: Optimize AArch64 code with LLVM LTO and PGO
        link: /learning-paths/servers-and-cloud-computing/pgo/
        type: learning-path
    - resource:
        title: Optimize AArch64 binaries with LLVM BOLT
        link: /learning-paths/servers-and-cloud-computing/bolt/
        type: learning-path
    - resource:
        title: Benchmark PostgreSQL with pgbench
        link: /learning-paths/servers-and-cloud-computing/postgresql-cobalt/benchmark-and-tuning/
        type: learning-path
    - resource:
        title: LLVM BOLT documentation
        link: https://github.com/llvm/llvm-project/tree/main/bolt
        type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---

You'll build and benchmark NGINX on Arm AGI CPU to measure the impact of compiler and post-link optimizations. You'll start with a ThinLTO baseline, apply IR-PGO and CSIR-PGO profiles, and optimize the linked binary with LLVM BOLT using BRBE branch data. You can then apply the same workflow to PostgreSQL in the optional extension.
