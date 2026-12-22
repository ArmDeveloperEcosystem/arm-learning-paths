---
title: Improve multimodal responses with self-consistency

description: Build and measure a weighted self-consistency pipeline for more reliable multimodal responses with llama-cpp-python.

minutes_to_complete: 60

who_is_this_for: This Learning Path is for AI developers who want to make local multimodal model responses more reliable without retraining the model.

learning_objectives: 
    - Generate several candidate responses for the same image and question.
    - Score candidate responses with length-normalized token probabilities.
    - Select a final answer with response-probability-weighted self-consistency.
    - Measure how key-value cache reuse reduces time to first token.

prerequisites:
    - An Arm64 computer with at least 16 GB of RAM and 8 GB of available storage. The steps and performance example were validated on a MacBook Pro with an M2 Pro and 16 GB of RAM.
    - Familiarity with Python functions and classes.
    - A basic understanding of how language models generate tokens.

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
armips: []
tools_software_languages:
    - Python
    - llama-cpp-python
    - JupyterLab
    - NumPy
    - uv
operatingsystems:
    - macOS
    - Linux
    - Windows

### Cross-platform metadata only
shared_path: true
shared_between:
    - laptops-and-desktops
    - servers-and-cloud-computing
    - mobile-graphics-and-gaming
    - embedded-and-microcontrollers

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
        link: https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/tree/0314792d7f1f7e229411f620751375812bb9faf2
        type: website
    - resource:
        title: llama-cpp-python documentation
        link: https://github.com/abetlen/llama-cpp-python
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
