---
title: Run llama.cpp on the Arm CPU of NVIDIA RTX Spark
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
  - "Access to an NVIDIA RTX Spark running Windows on Arm and permission to install development tools. For another Windows on Arm device, check the CPU build target, memory and tool compatibility before adapting these steps."
  - "Familiarity with PowerShell, source builds and HTTP requests."
  - "Disk space for a 33,585,500,064-byte model file, plus the compiler tools, source and build outputs."
  - "Available memory for the model, runtime buffers, context and operating system. The model-file size is not a RAM requirement; a minimum or peak RAM requirement was not measured."
  - "Internet access for downloading tools, source and model weights. After preparation, the example sends inference requests to the local machine."
  - "Optional profiling: an installed Performix application and a working loopback SSH connection to the Windows target, as described in the optional profiling section. The CPU CLI and API steps do not require SSH."
# Author and taxonomy values require editorial confirmation; keep this intake unpublished.
author: []
generate_summary_faq: false
rerun_summary: false
rerun_faqs: false
skilllevels: ""
subjects: ""
armips: []
tools_software_languages: []
operatingsystems: []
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
      link: /install-guides/performix/
      type: documentation

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
