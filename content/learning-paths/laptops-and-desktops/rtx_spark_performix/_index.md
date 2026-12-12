---
title: Profile Phi-4-mini CPU Inference on RTX Spark (Windows on Arm)
description: Run Phi-4-mini on the Arm CPU of NVIDIA RTX Spark N1X, compare inference threads, and inspect CPU hotspots with Arm Performix.
draft: true
cascade:
  draft: true
# Estimate, not measured end-to-end completion time.
minutes_to_complete: 60
who_is_this_for: Developers measuring local language-model CPU inference and reading profiles on Windows on Arm.
learning_objectives:
  - Prepare a native Arm64 Python environment and run Phi-4-mini CPU inference
  - Measure decode throughput and compare 4, 8 and 16 intra-op threads
  - Prepare matching symbols and collect a bounded Code Hotspots profile
  - Interpret self and inclusive samples with their measurement limitations
prerequisites:
  - A Windows on Arm machine with sufficient model and runtime memory; tested on NVIDIA RTX Spark N1X
  - Windows PowerShell 5.1 and access to official Python, model and symbol downloads
  - An installed Arm Performix application and a prepared SSH-accessible Windows target
  - A supported collector and driver configuration with profiling permissions
  - Basic familiarity with Python and command-line tools
author: Odin Shen
generate_summary_faq: true
rerun_summary: false
rerun_faqs: false
skilllevels: Advanced
subjects: AI/ML
armips:
  - Cortex-A
tools_software_languages:
  - Python
  - PowerShell
  - ONNX Runtime
operatingsystems:
  - Windows
further_reading:
  - resource:
      title: ONNX Runtime thread management
      link: https://onnxruntime.ai/docs/performance/tune-performance/threading.html
      type: documentation
  - resource:
      title: Arm Performix installation guide
      link: https://learn.arm.com/install-guides/performix/
      type: documentation
weight: 1
layout: learningpathall
learning_path_main_page: 'yes'
---
