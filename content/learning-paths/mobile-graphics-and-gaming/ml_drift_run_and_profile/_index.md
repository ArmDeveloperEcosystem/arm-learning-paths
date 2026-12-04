---
title: Run and profile ML Drift on Arm Mali GPUs

description: Build and run Stable Diffusion on an Android Mali GPU with ML Drift, inspect a unified shader, and profile GPU activity with Arm Streamline.
minutes_to_complete: 30
lastmod: 2026-10-30
who_is_this_for: GPU and system engineers who want to explore ML Drift and its unified shaders for GPU-accelerated workloads in custom graphics and inference runtimes.
learning_objectives:
    - Build and run Stable Diffusion on an Android device with an Arm Mali GPU.
    - Inspect a unified shader in the Stable Diffusion sample.
    - Capture and inspect Mali GPU activity with Arm Streamline.
prerequisites:
    - An Android device with an Arm Mali GPU
    - A macOS or Linux host computer with Android Studio and [Arm Performance Studio](/install-guides/ams/) installed
    - An installation of [Homebrew](https://brew.sh/) on your host computer, if you're using macOS
    - At least 2.13 GB of storage on both your host and Android device
    - Familiarity with C++ and command-line tools

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-04T20:00:52Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 6f7ef446c2e6c6dd1c2eb2e2a96e9418460569cf6f42905b52e5c90c4729cc29
  summary_generated_at: '2026-12-04T20:00:52Z'
  summary_source_hash: 6f7ef446c2e6c6dd1c2eb2e2a96e9418460569cf6f42905b52e5c90c4729cc29
  faq_generated_at: '2026-12-04T20:00:52Z'
  faq_source_hash: 6f7ef446c2e6c6dd1c2eb2e2a96e9418460569cf6f42905b52e5c90c4729cc29
  summary: >-
    You'll run and profile the ML Drift Stable Diffusion sample on an Android device with an Arm Mali GPU.
    First, you'll set up the host tools and prepare model data. You'll then build and run the OpenCL sample,
    retrieve its image, and inspect a Unified Compute Language shader excerpt. Finally, you'll capture
    Mali GPU activity with Arm Streamline and examine the timeline and sampled CPU functions.
  faqs:
  - question: Which Android SDK component do I need before running the CLI commands?
    answer: >-
      Complete Android Studio initial setup, then install **Android SDK Command-line Tools** in
      **SDK Manager**. Set `ANDROID_HOME` to your SDK directory, and add `platform-tools` and
      `cmdline-tools/latest/bin` to `PATH`.
  - question: Where do I run the model data download, and where are the files stored?
    answer: >-
      Run the commands from the ML Drift repository root. Download the vocabulary to
      `/tmp/sd_1_5/bpe_simple_vocab_16e6.txt.gz` and the FP16 weights to
      `/tmp/v1-5-pruned-emaonly-fp16.safetensors`. Then, extract the model weights into
      `/tmp/sd_1_5/`.
  - question: How much free space do I need before downloading the Stable Diffusion assets?
    answer: >-
      You need at least 2.13 GB of storage on both your host computer and Android device before
      downloading and deploying the model data.
  - question: What does the Functions view show after I load the capture?
    answer: >-
      In **Functions**, you can see sampled CPU function names, sample counts, and source locations.
      Use this view to identify frequently sampled CPU code. Its source attribution doesn't cover
      the shaders running on the GPU.
  - question: What build options should I use before profiling with Arm Streamline?
    answer: >-
      Build the Android arm64 sample with `-c opt`, `--copt=-g`, and `--strip=never`. These options
      keep release optimizations while retaining function names and source mappings for Streamline
      analysis.
# END generated_summary_faq

author: Kieran Hejmadi

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: AI/ML
armips:
    - Mali
tools_software_languages:
    - C++
    - OpenCL
    - ML Drift
    - Streamline
operatingsystems:
    - macOS
    - Android
    - Linux
further_reading:
    - resource:
        title: ML Drift launch announcement
        link: https://developers.googleblog.com/ml-drift-next-gen-gpu-aiml-inference-at-the-edge/
        type: blog
    - resource:
        title: ML Drift source repository
        link: https://github.com/google-ai-edge/ml-drift
        type: code
    - resource:
        title: Arm Streamline User Guide
        link: https://support.arm.com/documentation/101816/latest/
        type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
