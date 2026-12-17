---
title: Optimize server workloads with LLVM PGO and BOLT on Arm AGI CPU

description: Build and optimize NGINX (and optionally PostgreSQL) on Arm AGI CPU with ThinLTO, PGO, and LLVM BOLT using BRBE, then benchmark each stage.

minutes_to_complete: 90

who_is_this_for: This is an advanced topic for developers and performance engineers who build server software from source and want to measure the impact of compiler and post-link optimizations on Arm Linux using NGINX and PostgreSQL as example workloads.

learning_objectives:
    - Build a ThinLTO baseline and measure its throughput with a repeatable workload.
    - Collect and inspect intermediate representation profile-guided optimization (IR-PGO) and context-sensitive IR-PGO (CSIR-PGO) profiles, then use them to rebuild the application.
    - Record a branch profile with Linux Perf and use LLVM BOLT to optimize the linked binary.
    - Verify that each build serves the workload correctly and compare throughput across the optimization stages.

prerequisites:
    - An Arm AGI CPU system running Ubuntu 26.04 with Arm Branch Record Buffer Extension (BRBE) support enabled
    - Permission to add the LLVM APT repository and install LLVM 23 
    - The [Linux Perf](/install-guides/perf/) tool with permission to record user-space branch samples

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-17T16:57:38Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-4.1-mini
  prompt_template: summary-faq-v3
  source_hash: 32681778af17a0fc806b918d43d1e7f661a4b15ad0a6a8b8a421af422c87a603
  summary_generated_at: '2026-12-17T16:57:38Z'
  summary_source_hash: 32681778af17a0fc806b918d43d1e7f661a4b15ad0a6a8b8a421af422c87a603
  faq_generated_at: '2026-12-17T16:57:38Z'
  faq_source_hash: 32681778af17a0fc806b918d43d1e7f661a4b15ad0a6a8b8a421af422c87a603
  summary: >-
    You'll measure how compiler and post-link optimizations affect NGINX throughput on Arm
    AGI CPU. After preparing your LLVM toolchain and checking branch sampling, you'll build
    a ThinLTO baseline and define a repeatable workload. You'll train and apply IR-PGO and
    CSIR-PGO profiles, then optimize the linked binary with LLVM BOLT. Finally, you'll
    compare build throughput and optionally adapt the workflow to PostgreSQL.
  faqs:
  - question: Why should I use a fixed NGINX response for training and benchmarking?
    answer: >-
      Use a fixed response over loopback to reduce disk I/O and external network effects.
      With one worker process, you simplify compiler and BOLT profile collection. When you
      adapt the workflow, choose training traffic that represents your workload because your
      gains depend on how well the training matches it.
  - question: "Why can context-sensitive profiling produce a slower build?"
    answer: >-
      You can't assume that the extra calling-context detail from CSIR-PGO will make your
      build faster. In this fixed-response workload, you have little variation in calling
      context for it to exploit. Compare your measured results rather than assuming each stage
      increases throughput.
  - question: Which binary should I profile for BOLT?
    answer: >-
      Profile the CSIR-PGO binary, then pass that same binary to
      `perf2bolt` and `llvm-bolt`. If you skip the CSIR-PGO training stage, you can instead
      use your IR-PGO binary throughout the BOLT profiling and optimization steps.
  - question: How should I interpret small throughput differences between builds?
    answer: >-
      Compare the median throughput from three runs per build while keeping the workload
      and background load constant. Treat differences of less than about 1% as potentially
      within run-to-run variation. You should view the ordering of IR-PGO, CSIR-PGO, and BOLT
      as indicative rather than definitive.
  - question: What changes when I apply the workflow to PostgreSQL?
    answer: >-
      You pass profile flags through `COPT` instead of `CC` and use `pgbench` for training and
      benchmarking. Because your PostgreSQL server forks a backend for each client connection,
      you include `%p` in `LLVM_PROFILE_FILE` to keep per-process profile files. You also
      reinitialize the benchmark tables before each training or benchmark run.
# END generated_summary_faq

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
