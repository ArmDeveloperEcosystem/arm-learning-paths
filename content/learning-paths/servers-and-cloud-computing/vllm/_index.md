---
title: Build and run vLLM on Arm servers
description: Build vLLM from source on an Arm Linux server, run batch inference with a Hugging Face model, and expose the model through an OpenAI-compatible API.

minutes_to_complete: 45

who_is_this_for: This is an introductory topic for software developers and AI engineers interested in learning how to use the vLLM library on Arm servers.

learning_objectives:
    - Build vLLM from source on an Arm server.
    - Use a Qwen LLM from Hugging Face.
    - Run local batch inference using vLLM.
    - Create and interact with an OpenAI-compatible server provided by vLLM on your Arm server.

prerequisites:
    - An [Arm-based Linux instance](/learning-paths/servers-and-cloud-computing/csp/) from a cloud service provider, or a local Arm Linux computer running Ubuntu 24.04
    - At least 8 CPUs, 16 GB RAM, and 50 GB of disk storage on the instance or computer
    - A system that includes support for BFloat16.

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:31:43Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 83a9db3e48410234e660b7f2a28f8c2610aae5e3c7948da1678ce5feafc984f0
  summary_generated_at: '2026-12-07T22:31:43Z'
  summary_source_hash: 83a9db3e48410234e660b7f2a28f8c2610aae5e3c7948da1678ce5feafc984f0
  faq_generated_at: '2026-12-07T22:31:43Z'
  faq_source_hash: 83a9db3e48410234e660b7f2a28f8c2610aae5e3c7948da1678ce5feafc984f0
  summary: >-
    You'll build vLLM from source on an Arm Linux server and serve a Hugging Face model through an OpenAI-compatible
    API. First, you'll check BFloat16 support, install the CPU build, and run batched inference with a Qwen model.
    Then, you'll launch the API server and send it a request. You'll also learn how to authenticate before
    using a gated model.
  faqs:
  - question: How do I know if my system supports BFloat16 before building?
    answer: >-
      Run `lscpu | grep bf16`. If `bf16` appears in the CPU flags, your system supports the BFloat16 capability.
  - question: Do I need to download the model manually before running vLLM?
    answer: >-
      No. On first use, vLLM downloads the selected model from Hugging Face when your server has network
      access and any required permissions.
  - question: How do I use a model that requires access approval on Hugging Face?
    answer: >-
      Run `huggingface-cli login` and enter your token. Accept the terms of the gated model on its Hugging
      Face page before starting vLLM.
  - question: What result should I expect from batch inference with vLLM?
    answer: >-
      You should see generated text for the prompts. Check
      that the run completes without an error.
  - question: Can the OpenAI-compatible vLLM server run without an internet connection?
    answer: >-
      Yes, after you've installed the dependencies and downloaded the model while connected. The
      local server can then serve that available model without fetching it during startup.
# END generated_summary_faq

author: Jason Andrews

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: AI/ML
platforms:
  - AWS Graviton
  - Microsoft Azure Cobalt
  - Google Axion
  - Oracle Cloud Infrastructure (OCI) Ampere Compute
armips:
    - Neoverse
operatingsystems:
    - Linux
tools_software_languages:
    - vLLM
    - LLM
    - Generative AI
    - Python
    - Hugging Face

further_reading:
    - resource:
        title: vLLM Documentation
        link: https://docs.vllm.ai/
        type: documentation
    - resource:
        title: vLLM GitHub Repository
        link: https://github.com/vllm-project/vllm
        type: github
    - resource:
        title: Hugging Face Model Hub
        link: https://huggingface.co/models
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
