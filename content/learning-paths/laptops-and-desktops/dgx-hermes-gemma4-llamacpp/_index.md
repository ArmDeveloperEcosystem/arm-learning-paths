---
title: Run Hermes Agent with local Gemma 4 and llama.cpp on NVIDIA DGX Spark


description: Build llama.cpp with CUDA and Arm KleidiAI on NVIDIA DGX Spark, benchmark Gemma 4 models on GPU versus CPU, and run Hermes Agent with Gemma 4 E4B without cloud APIs.

minutes_to_complete: 60

who_is_this_for: Developers familiar with Linux, CMake, and LLM inference who want to run a local AI agent on NVIDIA DGX Spark.

learning_objectives:
    - Compile llama.cpp from source on NVIDIA DGX Spark with CUDA and Arm KleidiAI optimizations.
    - Download Gemma 4 E4B, 26B-A4B Mixture-of-Experts (MoE), and 31B from Hugging Face and benchmark GPU and CPU performance.
    - Serve Gemma 4 E4B on the GB10 GPU with a 64K context window and quantized key-value (KV) cache using llama-server.
    - Configure Nous Research Hermes Agent to use a local OpenAI-compatible endpoint and validate autonomous code-fixing workflows.

prerequisites:
    - An NVIDIA DGX Spark system (GB10 with 128 GB unified memory) running Ubuntu 24.04 LTS
    - At least 45 GB of free disk space for building llama.cpp and storing Gemma 4 models
    - Familiarity with the Linux command line, CMake builds, and basic large language model (LLM) inference concepts

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-01T19:25:59Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 4d402921b812f70236f80673cf12386305d3ff2bd95fc69e22b958dfbf2d5f00
  summary_generated_at: '2026-12-01T19:25:59Z'
  summary_source_hash: 4d402921b812f70236f80673cf12386305d3ff2bd95fc69e22b958dfbf2d5f00
  faq_generated_at: '2026-12-01T19:25:59Z'
  faq_source_hash: 4d402921b812f70236f80673cf12386305d3ff2bd95fc69e22b958dfbf2d5f00
  summary: >-
    You'll build llama.cpp with CUDA and Arm KleidiAI on NVIDIA DGX Spark, benchmark three Gemma 4
    models, and validate Hermes Agent with a local code-fixing task. First, you'll check the Arm CPU
    and CUDA environment, then compile llama.cpp and compare GPU and CPU inference. You'll serve Gemma
    4 E4B through a local API and connect Hermes Agent to it. Finally, you'll check that the agent repairs and
    runs a Python script.
  faqs:
  - question: How do I verify the DGX Spark CPU architecture and core layout before building?
    answer: >-
      Run `uname -m` and confirm it prints `aarch64`. Use `lscpu` to check for 20 CPU cores: 10
      Cortex-X925 and 10 Cortex-A725. Run `lscpu -e=CPU,CORE,MAXMHZ,MODELNAME` to inspect the
      logical CPU IDs and core types.
  - question: Which Gemma 4 model files should I download, and where should I place them?
    answer: >-
      Download the `Q4_0` GGUF files for Gemma 4 E4B, 26B-A4B, and 31B into
      `~/hermes-gemma4/llama.cpp/models/`. Use `hf download` commands,
      then check that all three files are present with `ls -lh ./models/gemma-4-*.gguf`.
  - question: How do I confirm the local model server is ready for Hermes Agent?
    answer: >-
      Keep `llama-server` running, then check `http://127.0.0.1:8080/v1/models` for the E4B
      model ID. Send the test request to `/v1/chat/completions`, and confirm that the response
      contains a reply and token usage. Use the reported model ID when you configure Hermes Agent.
  - question: What should I do when the Hermes Agent installer prompts me to sign in?
    answer: >-
      Press **Ctrl+C** to exit **Hermes Agent Setup Wizard**. Then, use `hermes config set`
      commands to select the `local` provider, set `model.base_url` to `http://127.0.0.1:8080/v1`,
      and select the E4B GGUF model. Confirm your settings with `hermes config show`.
  - question: How do I verify that Hermes Agent fixed the test script?
    answer: >-
      Run the agent prompt from `~/hermes-test-workspace` with Gemma 4 E4B active on your local
      `llama-server`. Check that Hermes Agent reads `metrics_parser.py`, changes both faulty lines,
      runs `python3 metrics_parser.py`, and reports `Average latency: 30.00 ms`.
# END generated_summary_faq

author: Jason Andrews
generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Advanced
subjects: Agentic AI
armips:
    - Neoverse
operatingsystems:
    - Linux
tools_software_languages:
    - llama.cpp
    - Hermes Agent
    - CMake
    - C++
    - Python

further_reading:
    - resource:
        title: llama.cpp GitHub repository
        link: https://github.com/ggml-org/llama.cpp
        type: website
    - resource:
        title: Nous Research Hermes Agent
        link: https://hermes-agent.nousresearch.com/
        type: website
    - resource:
        title: Gemma 4 GGUF models on Hugging Face
        link: https://huggingface.co/ggml-org
        type: website
    - resource:
        title: Orchestrate a local Hermes AI agent on NVIDIA DGX Spark
        link: /learning-paths/laptops-and-desktops/dgx_persistent_agent/
        type: learning-path
    - resource:
        title: Unlock quantized LLM performance on Arm-based NVIDIA DGX Spark
        link: /learning-paths/laptops-and-desktops/dgx_spark_llamacpp/
        type: learning-path

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
