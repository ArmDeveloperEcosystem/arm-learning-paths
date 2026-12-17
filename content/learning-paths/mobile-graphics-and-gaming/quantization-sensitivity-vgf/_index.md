---
title: Reduce quantization error with ExecuTorch and Arm VGF

draft: true
cascade:
    draft: true

description: Use ExecuTorch, Google Model Explorer, and the Arm VGF quantizer to find layers where keeping FP32 precision reduces INT8 output error.

minutes_to_complete: 90

who_is_this_for: This is an advanced topic for machine learning developers who want to investigate accuracy loss after quantizing a PyTorch model with the Arm Vulkan Graph Format (VGF) backend for Arm Mali GPUs.

learning_objectives:
    - Measure per-layer INT8 quantization error against an FP32 reference with the Arm VGF quantizer.
    - Locate layers with high quantization error in Google Model Explorer.
    - Measure how keeping each layer in FP32 changes the model's output.
    - Evaluate a mixed-precision configuration on new inputs.

prerequisites:
    - A Linux machine running Ubuntu 24.04 (no Arm GPU is required)
    - Experience with Python and PyTorch models

author: Elena Zhelezina

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

skilllevels: Advanced
subjects: AI/ML
armips:
    - Mali
tools_software_languages:
    - ExecuTorch
    - PyTorch
    - Python
    - VGF
    - Google Model Explorer
operatingsystems:
    - Linux

further_reading:
    - resource:
        title: ExecuTorch VGF quantization sensitivity example
        link: https://github.com/pytorch/executorch/blob/v1.6.0/examples/arm/vgf_quantization_sensitivity_toy_example.py
        type: website
    - resource:
        title: Visualize Arm models in Model Explorer
        link: https://github.com/pytorch/executorch/blob/v1.6.0/examples/arm/model-explorer.md
        type: documentation
    - resource:
        title: Inspect Arm model artifacts with Google Model Explorer
        link: /learning-paths/cross-platform/explore-model-artifacts-with-model-explorer/
        type: website
    - resource:
        title: Classify pet images with DeiT-Tiny and Arm VGF using ExecuTorch
        link: /learning-paths/mobile-graphics-and-gaming/deploy-deit-tiny-with-vgf/
        type: website

### FIXED, DO NOT MODIFY
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
