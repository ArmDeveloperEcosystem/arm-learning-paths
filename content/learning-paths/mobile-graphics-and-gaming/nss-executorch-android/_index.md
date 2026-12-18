---
title: Run Neural Super Sampling on Android with ExecuTorch and NX
description: Export an INT8 Neural Super Sampling model, build an ExecuTorch Android runner and verify shared GPU buffers on an NX-capable Arm Mali GPU.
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
  - A Mac with Apple silicon, macOS 14 or later and enough free storage for the 2.8 GB capture, dependencies and build artifacts
  - An arm64 Android device with an NX-capable Arm Mali GPU; the example was validated on Arm Mali G2-Ultra NX
author:
  - Varun Chari
  - Elena Zhelezina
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
  - NX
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
      title: Run an INT8 MatMul graph on Mali G2-Ultra NX
      link: /learning-paths/mobile-graphics-and-gaming/nx-101/
      type: learningpath
  - resource:
      title: Arm VGF library
      link: https://github.com/arm/ai-ml-sdk-vgf-library
      type: website

### FIXED, DO NOT MODIFY
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
