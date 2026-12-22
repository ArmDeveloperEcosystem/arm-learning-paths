---
title: Run Neural Super Sampling on Android with ExecuTorch and NX
description: Export an INT8 Neural Super Sampling model, build an ExecuTorch Android runner and verify shared GPU buffers on an NX-capable Arm Mali GPU.

minutes_to_complete: 90
who_is_this_for: Android graphics and machine learning developers who want to integrate a neural upscaler into a Vulkan frame pipeline.
learning_objectives:
  - Compile a quantization-aware trained  Neural Super Sampling (NSS) checkpoint into a Vulkan Graph Format (VGF)-backed ExecuTorch program.
  - Build a pinned ExecuTorch runtime with a local GPU resource binding patch.
  - Verify shared allocations, submission counts and high dynamic range (HDR) output hashes.
  - Measure completed frame latency on Android and detect suspended runs.
prerequisites:
  - A Mac with Apple silicon, macOS 14 or later, and enough free storage for the 2.8 GB capture, dependencies, and build artifacts
  - An Android device with a Mali G2-Ultra NX GPU

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-21T18:19:15Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-6.2-sol
  prompt_template: summary-faq-v3
  source_hash: a5c82067cc5473e04d207c6711873555962e29114e7d700a64ed0e7696d38377
  summary_generated_at: '2026-12-21T18:19:15Z'
  summary_source_hash: a5c82067cc5473e04d207c6711873555962e29114e7d700a64ed0e7696d38377
  faq_generated_at: '2026-12-21T18:19:15Z'
  faq_source_hash: a5c82067cc5473e04d207c6711873555962e29114e7d700a64ed0e7696d38377
  summary: >-
    You'll run NSS in a shared-resource Vulkan pipeline on
    Android with ExecuTorch. After preparing your toolchains, you'll export the 8-bit
    integer (INT8) model and compile matching shaders. You'll build and replay the
    Android application, verify reconstructed frames, and trace shared buffer
    allocations. Finally, you'll compare continuous and paced replay to interpret
    completed-frame latency.
  faqs:
  - question: Do I need to supply the high-resolution reference image when I replay the capture?
    answer: >-
      No. Replay captured inputs without supplying the high-resolution reference image
      to the Android runner. That image is used for training and evaluation.
  - question: Why do I use separate environments for the exporter and runtime?
    answer: >-
      You use released ExecuTorch Python packages for export and a newer pinned source
      revision for Android shared-device support. Keep Model Gym dependencies separate
      because their pinned versions differ from the exporter packages. Use the explicit
      Python paths in each step to preserve those environments.
  - question: Does continuous replay near 5 ms mean my game can sustain 60 frames per second?
    answer: >-
      No. Your measurements include preprocessing, inference, reconstruction, and completion. They don't include
      scene rendering or presentation. Compare continuous and 60 Hz runs on your device
      before assessing your frame budget.
  - question: Where do I check whether the frame used a shared Vulkan device?
    answer: >-
      Open `first-combined/pipeline.json` and confirm that `shared_device_verified` is
      `true`. Check `allocation_stats` for three application bindings and zero VGF-owned
      boundary allocations.
  - question: Are GPU copies expected when CPU boundary copies are zero?
    answer: >-
      Yes. You still need a GPU buffer-to-image copy for the temporal output. For this
      capture, expect `boundary_host_copy_bytes_per_frame` to be zero and
      `temporal_gpu_copy_bytes_per_frame` to be 2,088,960. You also retain startup
      uploads and output readback.
# END generated_summary_faq

author:
  - Varun Chari
  - Elena Zhelezina
generate_summary_faq: false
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
