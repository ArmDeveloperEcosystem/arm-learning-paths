---
title: Run Hermes Agent with Gemma 4 and llama.cpp on macOS

description: Build llama.cpp with Metal and Arm KleidiAI support on macOS, serve Gemma 4 E4B locally, and connect Hermes Agent to diagnose and fix code without cloud services.

minutes_to_complete: 45

who_is_this_for: Developers familiar with macOS, CMake, and LLM inference who want to run a local AI agent on Apple silicon.

learning_objectives:
    - Compile llama.cpp from source on macOS with Metal GPU and Arm KleidiAI optimizations.
    - Download Gemma 4 E4B from Hugging Face and benchmark Metal GPU versus CPU performance on Apple silicon.
    - Serve Gemma 4 E4B with a 64K context window and quantized key-value (KV) cache using llama-server.
    - Configure Nous Research Hermes Agent to use a local OpenAI-compatible endpoint and validate autonomous code-fixing workflows.

prerequisites:
    - An Apple silicon Mac running macOS with at least 16 GB of unified memory
    - At least 15 GB of free disk space for building llama.cpp and storing Gemma 4 E4B
    - Xcode Command Line Tools, Git, and CMake installed
    - Familiarity with the macOS Terminal, CMake builds, and basic large language model (LLM) inference concepts

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-01T20:57:55Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 9d93e5008188329bdc233255db7979e3e110d8a859349a75c25378d5bacaf893
  summary_generated_at: '2026-12-01T20:57:55Z'
  summary_source_hash: 9d93e5008188329bdc233255db7979e3e110d8a859349a75c25378d5bacaf893
  faq_generated_at: '2026-12-01T20:57:55Z'
  faq_source_hash: 9d93e5008188329bdc233255db7979e3e110d8a859349a75c25378d5bacaf893
  summary: >-
    You'll build llama.cpp with Metal and Arm KleidiAI on your Apple silicon Mac, then run Hermes Agent
    against a local Gemma 4 E4B server. First, you'll download the quantized model and compare GPU and CPU
    benchmarks. Next, you'll serve it with a 64K context window, quantized KV cache, and structured
    tool calling. Finally, you'll connect Hermes Agent to the local API and verify that it diagnoses
    and fixes two bugs in a Python script.
  faqs:
  - question: What should I compare in the Metal and CPU benchmarks?
    answer: >-
      Compare `pp512` prompt processing and `tg128` token generation in the `llama-bench` results.
      Use `-ngl 99` for Metal and `-ngl 0` for the CPU baseline. Set `-t` to your performance-core
      count, then compare your results with the Apple M4 Pro reference table.
  - question: Which llama-server settings should I use for Hermes Agent?
    answer: >-
      Bind `llama-server` to `127.0.0.1:8080` and set `-c 65536` for the 64K context window.
      Use `--jinja` for structured tool calls, `-ngl 99` for Metal offload, and
      `--cache-type-k q8_0 --cache-type-v q8_0` for the quantized KV cache.
  - question: Which Gemma 4 E4B file should I download, and where does it go?
    answer: >-
      From `~/hermes-gemma4/llama.cpp`, download the `Q4_0` GGUF file from
      `ggml-org/gemma-4-E4B-it-GGUF` into `./models/`. 
  - question: How do I connect Hermes Agent without selecting a cloud provider?
    answer: >-
      Press **Ctrl+C** when the **Hermes Agent Setup Wizard** asks you to sign in or select a cloud
      provider. Set `model.provider` to `local`, `model.base_url` to
      `http://127.0.0.1:8080/v1`, and `model.default` to
      `./models/gemma-4-E4B-it-Q4_0.gguf` with `hermes config set`.
  - question: What should I check if Hermes Agent can't connect or complete tool calls?
    answer: >-
      Check that `llama-server` is running and that `/v1/models` reports the model ID configured
      in `model.default`. Verify that `model.base_url` points to `http://127.0.0.1:8080/v1`.
      For tool calls, check `-c 65536` and `--jinja`. If long requests time out, set
      `HERMES_API_TIMEOUT=1800` in `~/.hermes/.env`.
# END generated_summary_faq

author: Jason Andrews

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Advanced
subjects: Agentic AI
armips: []
operatingsystems:
    - macOS
tools_software_languages:
    - llama.cpp
    - Hermes Agent
    - Metal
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
        title: Gemma 4 E4B GGUF models on Hugging Face
        link: https://huggingface.co/ggml-org/gemma-4-E4B-it-GGUF
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
