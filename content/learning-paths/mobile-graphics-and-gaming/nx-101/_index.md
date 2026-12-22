---
title: Run an INT8 MatMul graph on Mali G2-Ultra NX

description: Convert a TOSA MatMul graph to VGF, build an Android C++ application with Scenario Runner, and verify INT32 results on a Mali G2-Ultra NX device.

minutes_to_complete: 60

who_is_this_for: AI developers with C++ experience who want to run a graph on Mali G2-Ultra neural accelerators (NX). No prior Vulkan experience is required.

learning_objectives:
    - Identify the roles of Tensor Operator Set Architecture (TOSA), Vulkan Graph Format (VGF), and Scenario Runner in the NX workflow.
    - Build and run an INT8 matrix multiplication (MatMul) graph on a Mali G2-Ultra NX device.
    - Verify the output tensor against an INT32 reference result.

prerequisites:
    - A host computer with internet access, a Bash shell, and an OS and CPU architecture that's supported by Model Converter 0.10.0 and [Android NDK r29](/install-guides/android-ndk/)
    - Python 3, Git, CMake 3.25 or later, Ninja, and adb on the host computer
    - Basic C++ programming experience
    - An arm64 Android phone running Android 15 or later with [Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx)

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-09T21:02:21Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 0b9606a3aab50f84402f8216dfc8279bf07f161995a77aba1bf406d1a6d26318
  summary_generated_at: '2026-12-09T21:02:21Z'
  summary_source_hash: 0b9606a3aab50f84402f8216dfc8279bf07f161995a77aba1bf406d1a6d26318
  faq_generated_at: '2026-12-09T21:02:21Z'
  faq_source_hash: 0b9606a3aab50f84402f8216dfc8279bf07f161995a77aba1bf406d1a6d26318
  summary: >-
    You'll run an INT8 MatMul graph on Mali G2-Ultra NX with an Android C++ application
    and verify its INT32 output. First, you'll check your host tools and phone, convert a
    TOSA graph to VGF, and generate input tensors. You'll write the application with
    Scenario Runner and cross-compile it with the Android NDK. Finally, you'll run the application on
    your phone and compare the downloaded output with a known reference.
  faqs:
  - question: How do TOSA, VGF, and Scenario Runner fit together?
    answer: >-
      Use Tensor Operator Set Architecture (TOSA) to describe your matrix multiplication (MatMul) operation and tensor types. Convert your graph to
      Vulkan Graph Format (VGF) with Model Converter. In your Android application, use
      Scenario Runner to load the VGF, bind tensors, and submit the graph through Vulkan.
      Then, read back the output.
  - question: How do the two graph-conversion steps differ?
    answer: >-
      The first conversion step involves converting `matmul.mlir` into `build/matmul.tosa`, a binary representation
      of your TOSA graph. The second converstion step involves converting that FlatBuffer into `matmul.vgf`. `matmul.vgf`
      packages the graph with its tensor shapes, element types, and bindings for deployment.
      Use `--require-static-shape` in the second step to check that your graph has fixed tensor shapes.
  - question: Which tensor details need to match the graph metadata?
    answer: >-
      Keep the `(1, 2, 2)` shape for all three tensors. Use signed INT8 for inputs `a` and
      `b` and INT32 for `result`. Bind them to descriptor set 0 at bindings 0, 1, and 2,
      respectively. Match these bindings to the VGF metadata.
  - question: Why does the build use a pinned set of dependency revisions?
    answer: >-
      Keep the revisions in `fetch.sh` together because the application uses Scenario Runner
      interfaces from that pinned source set. Keep internet access available during CMake
      configuration to download the pinned `stb_image.h` and `stb_image_write.h`
      headers.
  - question: When should I use a framework exporter instead of writing TOSA by hand?
    answer: >-
      Write TOSA by hand for a small graph when you want to inspect every operation and tensor type.
      For larger models, start with a framework such as PyTorch or TensorFlow. Use a compatible
      exporter to lower the operations to TOSA. Check both exporter and target support when
      choosing a model.
# END generated_summary_faq

author: Jerry Ge

# New Learning Paths are opted in for the next manual generated summary/FAQ run.
# The generator resets this to false after a successful write.
generate_summary_faq: false

# Optional one-shot controls: set either field to true to regenerate just that
# generated section the next time the summary/FAQ tool runs. The tool resets
# them to false after a successful write.
rerun_summary: false
rerun_faqs: false

### Tags

skilllevels: Advanced
subjects: AI/ML
armips:
    - Mali GPU NX
tools_software_languages:
    - C++
    - Bash
    - NX
operatingsystems:
    - macOS
    - Android

further_reading:
    - resource:
        title: Prepare models for neural graphics with Arm neural technology
        link: /learning-paths/mobile-graphics-and-gaming/preparing-models-for-nt/
        type: learningpath
    - resource:
        title: TOSA 1.0 Specification
        link: https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html
        type: documentation
    - resource:
        title: ML SDK for Vulkan
        link: https://arm.github.io/ai-ml-sdk-for-vulkan/
        type: documentation
    - resource:
        title: Scenario Runner
        link: https://github.com/arm/ai-ml-sdk-scenario-runner
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
