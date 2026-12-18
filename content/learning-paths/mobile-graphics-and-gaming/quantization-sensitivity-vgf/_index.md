---
title: Analyze quantization error with ExecuTorch and Arm VGF

description: Use ExecuTorch, Google Model Explorer, and the Arm VGF quantizer to locate INT8 error, test FP32 fallbacks, and validate mixed-precision choices.

minutes_to_complete: 90

who_is_this_for: This is an advanced topic for machine learning developers familiar with Python and PyTorch who want to investigate accuracy loss after quantizing a model for the VGF backend on a Mali GPU with dedicated neural accelerators (NX), such as Arm Mali G2-Ultra NX.

learning_objectives:
    - Distinguish local quantization error from its effect on the final output of a model.
    - Measure per-layer INT8 quantization error against an FP32 reference with the Arm Vulkan Graph Format (VGF) quantizer.
    - Locate layers with high quantization error in Google Model Explorer.
    - Measure how keeping each layer in FP32 changes model output.
    - Evaluate a mixed-precision configuration on new inputs.
    - (Optional) Extend the workflow to a real image classifier (DeiT-Tiny). 

prerequisites:
    - A computer running Ubuntu 24.04 with at least 5 GB of free storage
    - Ability to read Python, follow data through PyTorch modules, and interpret numerical model outputs
    - (Optional) Access to a a Hugging Face account and acceptance the ImageNet Terms of Access (non-commercial research and educational use) for the optional DeiT-Tiny investigation

author: Elena Zhelezina

generate_summary_faq: true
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
    - NX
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
