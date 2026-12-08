---
title: Deploy TypeScript on Google Cloud C4A virtual machines

minutes_to_complete: 30

who_is_this_for: This is an introductory topic for developers deploying and optimizing TypeScript workloads on Arm64 Linux environments, specifically using Google Cloud C4A virtual machines powered by Axion processors.

learning_objectives:
  - Provision an Arm-based SUSE Linux Enterprise Server (SLES) virtual machine (VM) on Google Cloud. 
  - Install TypeScript on a SUSE Arm64 C4A instance.
  - Validate TypeScript functionality by creating, compiling, and running a TypeScript script on a Arm64 VM.
  - Benchmark TypeScript performance by using a JMH-style custom benchmark with the perf_hooks module.

prerequisites:
  - A [Google Cloud Platform (GCP)](https://cloud.google.com/free) account with billing enabled
  - Basic familiarity with [TypeScript](https://www.typescriptlang.org/) and Node.js runtime environment

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:32:41Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: bccb27680293bf9bc359a581d5e87a1a6d469b5d0b5804ccc2697b9027d49abc
  summary_generated_at: '2026-12-07T22:32:41Z'
  summary_source_hash: bccb27680293bf9bc359a581d5e87a1a6d469b5d0b5804ccc2697b9027d49abc
  faq_generated_at: '2026-12-07T22:32:41Z'
  faq_source_hash: bccb27680293bf9bc359a581d5e87a1a6d469b5d0b5804ccc2697b9027d49abc
  summary: >-
    You'll set up TypeScript on a Google Axion C4A VM running SUSE Linux, and measure a small workload. First, you'll
    create the VM, install Node.js and TypeScript, and compile and run a baseline program. Then, you'll
    write a benchmark by using Node.js `perf_hooks`, repeat the workload, and calculate its average runtime.
    You can use the measurements as a starting point for testing your own TypeScript code.
  faqs:
  - question: Which machine type and OS image should I select for the VM?
    answer: >-
      Select `c4a-standard-4` and a SUSE Linux Enterprise Server Arm64 image.
  - question: How do I verify that TypeScript is installed and working on SLES?
    answer: >-
      Compile a simple `.ts` file with `tsc` and run the resulting JavaScript file. Successful compilation
      and output confirm that your TypeScript setup works.
  - question: Where should I place the benchmark code, and what output should I expect?
    answer: >-
      Create `benchmark_jmh.ts` in your project directory. The benchmark uses Node.js `perf_hooks` to
      repeat the workload and print an average runtime.
  - question: Why might the first benchmark iteration take longer?
    answer: >-
      You might see a longer runtime on the first iteration while Node.js performs initial just-in-time
      compilation and optimization. Later iterations can benefit from this warm-up.
  - question: Why install @types/node in the TypeScript project?
    answer: >-
      Install `@types/node` so that TypeScript recognizes Node.js built-in APIs such as `fs`,
      `path`, and `process`. Use `npm install --save-dev @types/node` to add it as a development dependency.
# END generated_summary_faq

author: Pareena Verma

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

##### Tags
skilllevels: Introductory
subjects: Web
platforms:
  - Google Axion

armips:
  - Neoverse

tools_software_languages:
  - TypeScript
  - Node.js
  - npm

operatingsystems:
  - Linux

# ================================================================================
#       FIXED, DO NOT MODIFY
# ================================================================================
further_reading:
  - resource:
      title: Google Cloud documentation
      link: https://cloud.google.com/docs
      type: documentation

  - resource:
      title: TypeScript documentation
      link:  https://www.typescriptlang.org/docs/
      type: documentation

  - resource:
      title: TypeScript Benchmark documentation
      link: https://tech.spiko.io/posts/benchmarking-typescript-type-checking/
      type: documentation

weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
