---
title: Run an INT8 MatMul graph on Mali G2-Ultra NX

description: Convert a TOSA MatMul graph to VGF, build an Android C++ application with Scenario Runner, and verify INT32 results on a Mali G2-Ultra NX device.

minutes_to_complete: 60

who_is_this_for: AI developers with C++ experience who want to run a graph on Mali G2-Ultra neural accelerators (NX). No prior Vulkan experience is required.

learning_objectives:
    - Identify the roles of Tensor Operator Set Architecture (TOSA), Vulkan Graph Format (VGF), and Scenario Runner in the NX workflow.
    - Build and run an INT8 MatMul graph on a Mali G2-Ultra NX device.
    - Verify the output tensor against an INT32 reference result.

prerequisites:
    - A host computer with internet access, a Bash shell, and an OS and CPU architecture that's supported by Model Converter 0.10.0 and [Android NDK r29](/install-guides/android-ndk/) 
    - Python 3, Git, CMake 3.25 or later, Ninja, and adb on the host computer
    - Basic C++ programming experience
    - An Arm64 Android phone running Android 15 or later with [Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx)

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
        title: Scenario-Runner
        link: https://github.com/arm/ai-ml-sdk-scenario-runner
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
