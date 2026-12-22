---
title: Run vLLM inference with quantized models and benchmark on Arm servers

minutes_to_complete: 60

who_is_this_for: This is an introductory topic for developers interested in running inference on quantized models. 

learning_objectives: 
    - Install a recent release of vLLM.
    - Run both quantized and non-quantized variants of Llama3.1-8B and Whisper using vLLM.
    - Evaluate and compare model performance and accuracy using vLLM's bench CLI and the Language Model Evaluation Harness.

prerequisites:
    - An Arm-based Linux server (Ubuntu 22.04+ recommended) with a minimum of 32 vCPUs, 96 GB RAM, and 64 GB free disk space
    - Python 3.12 and basic familiarity with Hugging Face Transformers and quantization schemes

description: Learn how to run Llama 3.1 8B and Whisper inference with BF16 and W8A8 quantized models on Arm servers, then compare throughput and accuracy with vLLM benchmark tools.

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:35:23Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: be4c18f2661aefb04909f772fc5c984be64af580afe66e982fc978398bb06066
  summary_generated_at: '2026-12-07T22:35:23Z'
  summary_source_hash: be4c18f2661aefb04909f772fc5c984be64af580afe66e982fc978398bb06066
  faq_generated_at: '2026-12-07T22:35:23Z'
  faq_source_hash: be4c18f2661aefb04909f772fc5c984be64af580afe66e982fc978398bb06066
  summary: >-
    You'll install vLLM on an Arm Linux server and compare BF16 and W8A8 model runs. You'll serve Llama 3.1 8B
    and Whisper large-v3 through OpenAI-compatible endpoints, then test inference with client scripts.
    Next, you'll benchmark Llama throughput with the ShareGPT dataset and inspect batching settings. You'll
    use the Language Model Evaluation Harness to compare model accuracy and interpret the results for your workload.
  faqs:
  - question: Which model identifier should I use for non-quantized and W8A8 runs?
    answer: >-
      Use `meta-llama/Llama-3.1-8B` and `RedHatAI/Meta-Llama-3.1-8B-quantized.w8a8` for Llama. For
      Whisper, use `openai/whisper-large-v3` and `RedHatAI/whisper-large-v3-quantized.w8a8`.
  - question: How do I know that the vLLM API server is ready to accept requests?
    answer: >-
      Wait for `Application startup complete` in the server output. You can then send the documented
      client request to the endpoint on port `8000`.
  - question: Which vLLM bench parameters should I focus on first?
    answer: >-
      Start with `--max-model-len` and `--max-num-batched-tokens` to control sequence length and tokens
      processed per batch. Use the example values as a baseline and adjust for your workload.
  - question: What result should I expect from the bench CLI, and what dataset is used?
    answer: >-
      Run the `vllm bench` example with the ShareGPT dataset. Compare its reported throughput across
      runs made with the same model and workload settings.
  - question: How should I compare accuracy between quantized and non-quantized models?
    answer: >-
      Run the same Language Model Evaluation Harness tasks for BF16 and W8A8 model variants, then compare their
      reported scores. Keep task and evaluation settings consistent.
# END generated_summary_faq

author:
  - Anna Mayne
  - Nikhil Gupta
  - Marek Michałowski

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: AI/ML
armips:
    - Neoverse
tools_software_languages:
    - vLLM
    - Python
    - PyTorch
    - Hugging Face
operatingsystems:
    - Linux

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
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
