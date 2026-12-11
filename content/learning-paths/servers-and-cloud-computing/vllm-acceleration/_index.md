---
title: Run vLLM inference with INT4 quantization on Arm servers

minutes_to_complete: 60

who_is_this_for: This is an introductory topic for developers interested in building and optimizing vLLM for Arm-based servers. 

learning_objectives:
    - Build an optimized vLLM for aarch64 with oneDNN and the Arm Compute Library (ACL).
    - Set up all runtime dependencies including PyTorch, llmcompressor, and Arm-optimized libraries.
    - Quantize a large language models (LLM) DeepSeek‑V2‑Lite to 4-bit integer (INT4) precision.
    - Run and serve both quantized and BF16 (non-quantized) variants using vLLM.
    - Use OpenAI‑compatible endpoints and understand sequence and batch limits.
    - Evaluate accuracy using the Language Model Evaluation Harness on BF16 and INT4 models with vLLM.

prerequisites:
    - An Arm-based Linux server (Ubuntu 22.04+ recommended) with a minimum of 32 vCPUs, 64 GB RAM, and 64 GB free disk space
    - Python 3.12 and basic familiarity with Hugging Face Transformers and quantization

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:35:02Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: b2e80d52d675065a9533d5bac8cffc03f573d2aba638686f2dfc66341fe03f21
  summary_generated_at: '2026-12-07T22:35:02Z'
  summary_source_hash: b2e80d52d675065a9533d5bac8cffc03f573d2aba638686f2dfc66341fe03f21
  faq_generated_at: '2026-12-07T22:35:02Z'
  faq_source_hash: b2e80d52d675065a9533d5bac8cffc03f573d2aba638686f2dfc66341fe03f21
  summary: >-
    You'll build vLLM for an Arm server, quantize a model to INT4, and compare it with BF16 inference. First, you'll
    prepare the CPU backend with oneDNN and the Arm Compute Library, then quantize DeepSeek-V2-Lite.
    Next, you'll serve the model through vLLM and adjust request limits for available memory. You'll use
    the Language Model Evaluation Harness to compare accuracy across BF16 and INT4 runs.
  faqs:
  - question: Can I delete the vLLM source directory after installing the wheel?
    answer: >-
      No. Keep the local source directory when following the build steps. You still need the
      C++ extensions and runtime libraries that it contains for CPU inference on aarch64 after installing the wheel.
  - question: Which packages do I install to quantize DeepSeek‑V2‑Lite to INT4?
    answer: >-
      Install `compressed-tensors` and `llmcompressor` before running
      the DeepSeek-V2-Lite INT4 script.
  - question: How do I choose max_model_len and max_num_batched_tokens?
    answer: >-
      `max_model_len` limits the length of an individual request. `max_num_batched_tokens` limits the
      total tokens processed in one batch across requests. Adjust both to fit your available memory
      and compare throughput.
  - question: How can I adjust the number of concurrent inference requests?
    answer: >-
      Change `CONCURRENCY` in `batch_test.py`. You start with a limit of eight simultaneous requests that are
      enforced by a semaphore. Adjust this value to vary the load on your vLLM server.
  - question: How do I verify that accuracy comparisons between BF16 and INT4 completed correctly?
    answer: >-
      Run the same Language Model Evaluation Harness tasks against each served model variant. Compare the reported
      BF16 and INT4 scores after both evaluations complete.
# END generated_summary_faq

author:
   - Nikhil Gupta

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
    - LM Evaluation Harness
    - LLM
    - Generative AI
    - Python
    - PyTorch
    - Hugging Face

further_reading:
    - resource:
        title: vLLM Documentation
        link: https://docs.vllm.ai/
        type: documentation
    - resource:
        title: vLLM GitHub Repository
        link: https://github.com/vllm-project/vllm
        type: website
    - resource:
        title: Hugging Face Model Hub
        link: https://huggingface.co/models
        type: website
    - resource:
        title: Build and Run vLLM on Arm Servers
        link: /learning-paths/servers-and-cloud-computing/vllm/
        type: website
    - resource:
        title: LM Evaluation Harness (GitHub)
        link: https://github.com/EleutherAI/lm-evaluation-harness
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
