---
title: Hermes Agent with CPU Inference on RTX Spark (Windows on Arm)
description: Connect Hermes Agent to a CPU-hosted Nemotron model on NVIDIA RTX Spark N1X, complete a local file task, and verify its output and Arm64 runtime.
draft: true
cascade:
  draft: true
# Estimated duration; not an end-to-end measured completion time.
minutes_to_complete: 60
who_is_this_for: Developers connecting desktop AI agents to local model APIs on Windows on Arm.
learning_objectives:
  - Start and check a CPU-only llama.cpp model endpoint
  - Configure Hermes Agent to use a local Nemotron model
  - Complete a file task and verify its output and unchanged inputs
  - Inspect the native Arm64 Python runtime and loaded binaries
prerequisites:
  - A Windows on Arm computer; the tested platform is NVIDIA RTX Spark N1X
  - Windows PowerShell 5.1 and permission to run reviewed local scripts
  - The CPU-only llama.cpp build and verified Nemotron GGUF from the RTX Spark CPU Learning Path
  - Permission to install the Arm64 Hermes Agent desktop application
  - Sufficient available memory for the model and a 64000-token server context
author: Odin Shen
generate_summary_faq: true
rerun_summary: false
rerun_faqs: false
skilllevels: Intermediate
subjects: Agentic AI
armips:
  - Cortex-A
tools_software_languages:
  - Python
  - PowerShell
  - llama.cpp
operatingsystems:
  - Windows
further_reading:
  - resource:
      title: Hermes Agent source and documentation
      link: https://github.com/NousResearch/hermes-agent
      type: documentation
  - resource:
      title: llama.cpp source and documentation
      link: https://github.com/ggml-org/llama.cpp
      type: documentation
weight: 1
layout: learningpathall
learning_path_main_page: 'yes'
---
