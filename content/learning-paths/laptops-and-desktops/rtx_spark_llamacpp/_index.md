---
title: llama.cpp CPU Inference on RTX Spark (Windows on Arm)
description: Build native Arm64 llama.cpp on RTX Spark running Windows, run Nemotron on the CPU, and expose inference through a local API.
# Editorial estimate; tool and model download times vary.
minutes_to_complete: 90
who_is_this_for: Developers building local CPU inference applications on NVIDIA RTX Spark running Windows on Arm, with a reference workflow adaptable to compatible Windows on Arm devices.
learning_objectives:
  - Build and inspect a native Arm64 CPU runtime on Windows.
  - Verify a large Nemotron model and generate a bounded CPU response.
  - Serve the CPU model through a local HTTP API and stop the temporary server.
  - Optionally inspect native CPU function hotspots with Arm Performix.
prerequisites:
  - "An NVIDIA RTX Spark running Windows on Arm, with permission to install development tools."
  - "Familiarity with PowerShell, source builds, and HTTP requests."
  - "At least 35 GB of disk space for the model, plus space for tools and build files, and enough memory to run the model."
  - "Internet access to download the tools, source, and model."
# Author and taxonomy values require editorial confirmation; keep this intake unpublished.
author: Odin Shen

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false
skilllevels: Introductory
subjects: AI/ML
armips:
    - Cortex-A
    - Cortex-X
operatingsystems:
    - Windows
tools_software_languages:
    - PowerShell
    - CMake
    - llama.cpp
draft: true
cascade:
  draft: true
further_reading:
  - resource:
      title: llama.cpp source and documentation
      link: https://github.com/ggml-org/llama.cpp
      type: documentation
  - resource:
      title: NVIDIA Nemotron model card
      link: https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16
      type: documentation
  - resource:
      title: Windows on Arm overview
      link: https://learn.microsoft.com/en-us/windows/arm/overview
      type: documentation
  - resource:
      title: Arm Performix installation guide
      link: https://learn.arm.com/learning-paths/laptops-and-desktops/dgx_spark_llamacpp/
      type: documentation
  - resource:
      title: Arm Performix installation guide
      link: /install-guides/performix/
      type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
