---
title: Run Neural Super Sampling on Android with ExecuTorch and Arm Mali
description: Export an INT8 Neural Super Sampling model, build an ExecuTorch Android runner and verify shared GPU buffers between Vulkan shaders and a VGF graph on Arm Mali.
draft: true
cascade:
    draft: true
minutes_to_complete: 90
who_is_this_for: Android graphics and machine learning developers who want to integrate a neural upscaler into a Vulkan frame pipeline.
learning_objectives:
  - Compile a quantization-aware trained NSS checkpoint into a VGF-backed ExecuTorch program.
  - Build a pinned ExecuTorch runtime with a local GPU resource binding patch.
  - Verify shared allocations, submission counts and HDR output hashes.
  - Measure completed frame latency on Android and detect suspended runs.
prerequisites:
  - A Mac with Apple silicon, Python 3.12 and Android platform-tools
  - An authorized arm64 Android device with an Arm Mali GPU and the required Vulkan extensions for device exercises
  - Familiarity with a terminal, C++ and Vulkan command buffers
  - Space for the 2.8 GB dataset, Android NDK, Python packages and native build
author: Varun Chari
generate_summary_faq: true
rerun_summary: false
rerun_faqs: false
skilllevels: Advanced
subjects: Graphics
armips:
  - Mali
tools_software_languages:
  - ExecuTorch
  - PyTorch
  - Vulkan
  - C++
  - Python
operatingsystems:
  - Android
  - macOS
further_reading:
  - resource:
      title: Arm NX Lab Android example on GitHub
      link: https://github.com/varunchariArm/arm-nx-lab/tree/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android
      type: documentation
  - resource:
      title: ExecuTorch shared Vulkan and VGF example
      link: https://github.com/pytorch/executorch/tree/7deb8293656234110e9a499ffcf370016e00452e/examples/arm/vgf_vulkan_shared
      type: documentation
  - resource:
      title: Arm Neural Super Sampling model and license
      link: https://huggingface.co/Arm/neural-super-sampling
      type: website
  - resource:
      title: Arm Neural Graphics Model Gym
      link: https://github.com/arm/neural-graphics-model-gym
      type: documentation
  - resource:
      title: Android Debug Bridge commands
      link: https://developer.android.com/tools/adb
      type: documentation
  - resource:
      title: Arm VGF library
      link: https://github.com/arm/ai-ml-sdk-vgf-library
      type: website

### FIXED, DO NOT MODIFY
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
