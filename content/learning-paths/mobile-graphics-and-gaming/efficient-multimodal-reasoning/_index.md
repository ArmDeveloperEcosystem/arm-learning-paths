---
title: Improving Multimodal Reasoning via Self-Consistency 

description: Complementary learning path on improving visual reasoning accuracy via test-time inference, by implementing self-consistency using llama-cpp-python

minutes_to_complete: 60

who_is_this_for: This learning path is for AI Developers who want to improve reasoning accuracy and inference efficiency of Multimodal Large Language Models (MLLMs) during inference-time locally, using llama-cpp-python.

learning_objectives: 
    - Implement response-probability-weighted self-consistency to aggregate multiple independent reasoning chains and select a final answer.
    - Extract token log probabilities from llama-cpp-python and calculate length-normalized response likelihood scores.
    - Implement KV cache reuse to avoid redundant multimodal input processing across reasoning chains.
    - Comparing performances with and without KV Cache Restoration using Time to First Token (TTFT) metric

prerequisites:
    - Familiarity with Python programming, including classes, inheritance.
    - Fundamental understanding of large language models and multimodal large language models.
    - Familiarity with running inference using llama-cpp-python.
    - Basic understanding of the prefill and autoregressive decoding phases of LLM inference.
    - Basic understanding of token sampling and sampling parameters, such as temperature.
    - Familiarity with setting up and using `.ipynb` notebooks. 

author: Jessie Huang, Arm

draft: true
cascade:
    draft: true

# New Learning Paths are opted in for the next manual generated summary/FAQ run.
# The generator resets this to false after a successful write.
generate_summary_faq: true

# Optional one-shot controls: set either field to true to regenerate just that
# generated section the next time the summary/FAQ tool runs. The tool resets
# them to false after a successful write.
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Advanced
subjects: AI/ML
armips:
    - Cortex-A
tools_software_languages:
    - Python
    - llama-cpp-python
operatingsystems:
    - macOS
    - Linux
    - Windows

further_reading:
    - resource:
        title: Confidence Improves Self-Consistency in LLMs
        link: https://arxiv.org/pdf/2502.06233   
        type: website
    - resource:
        title: Self-Consistency Improves Chain of Thought Reasoning in Language Models
        link: https://arxiv.org/pdf/2203.11171
        type: website
    - resource:
        title: Quantized Gemma-4-E2B model and projector files
        link: https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/tree/main  
        type: website
    - resource:
        title: Let's Connect via LinkedIn!
        link: https://www.linkedin.com/in/jessie-ching-yee-huang
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
