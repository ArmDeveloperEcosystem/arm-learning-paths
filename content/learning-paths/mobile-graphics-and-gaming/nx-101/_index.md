---
title: NX 101 - How to run a simple Matmul on Mali NX?
draft: true
cascade:
    draft: true
description: Learn how to program the Neural Accelerator (NX) in the latest Arm Mali G2 NX GPU

minutes_to_complete: 60

who_is_this_for: AI Developers who wish to develop on Arm Mali NX devices but without Vulkan Experience.

learning_objectives:
    - Understand the NX engine in the latest Mali G2 GPU.
    - Program a simple Matmul example to execute on Arm Mali NX device.

prerequisites:
    - C++ programming experience
    - An Arm64 phone running Android 15 or later with an [Arm Mali G2-Ultra NX GPU](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) and native Vulkan ML driver support. This example was tested on a Xiaomi 18 Fold with Xiaomi XRING O3. [Check your phone's Vulkan support](1-overall-workflow/#check-your-phone) before building.
    - A host computer with Bash, Python 3, Git, CMake 3.25 or later, and Ninja on your `PATH`. The example was tested with Python 3.12.
    - The [Android NDK](https://developer.android.com/studio/projects/install-ndk) on your host. Use r28c (`28.2.13676358`) to match the tested setup.
    - Install [Android SDK Platform-Tools](https://developer.android.com/tools/adb) on your host. Add the `platform-tools` directory to your `PATH` and run `adb version` to confirm that ADB is available.

author: Jerry Ge

# New Learning Paths are opted in for the next manual generated summary/FAQ run.
# The generator resets this to false after a successful write.
generate_summary_faq: true

# Optional one-shot controls: set either field to true to regenerate just that
# generated section the next time the summary/FAQ tool runs. The tool resets
# them to false after a successful write.
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Intermediate
subjects: AI/ML
armips:
    - Mali GPU NX
tools_software_languages:
    - C++
    - Bash
operatingsystems:
    - macOS
    - Android

further_reading:
    - resource:
        title: TOSA 1.0 Specification
        link: https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html
        type: documentation
    - resource:
        title: ML SDK for Vulkan
        link: https://arm.github.io/ai-ml-sdk-for-vulkan/
        type: documentation
    - resource:
        title: Scenario-Runner
        link: https://github.com/arm/ai-ml-sdk-scenario-runner
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
