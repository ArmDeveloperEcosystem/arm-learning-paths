---
title: "Maximize computing throughput on Arm Mali G2-Ultra NX"
description: Estimate the theoretical INT8 peak of Arm's Neural Accelerator (NX) and use a Conv2D benchmark to identify what limits throughput on an Android phone.

draft: true
cascade:
    draft: true

minutes_to_complete: 120

who_is_this_for: "GPU and ML developers who want to measure max computing throughput on Arm Mali G2-Ultra NX and understand how hardware design and data reuse affect it."

learning_objectives:
    - Calculate the theoretical INT8 peak from the number of NX cores, MAC rate, and NX clock frequency.
    - Use a roofline model to reason about Conv2D compute throughput and memory traffic.
    - Measure dense INT8 Conv2D throughput on an Android phone.
    - Distinguish Conv2D throughput from end-to-end application latency.

prerequisites:
    - Know how to run a simple network on [Arm Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx). You can follow this article [Run an INT8 MatMul graph on Mali G2-Ultra NX](../nx-101/).
    - "For the phone experiment, an Arm64 Android phone with native Vulkan ML support and an [Arm Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) GPU."
    - "For the phone experiment, a host computer with Git, CMake, Ninja, Python, the Android NDK, and [Android Debug Bridge](https://developer.android.com/tools/adb)."

author: Jerry Ge

generate_summary_faq: true
rerun_summary: false
rerun_faqs: false

skilllevels: Advanced
subjects: AI/ML
armips:
    - Mali GPU NX
tools_software_languages:
    - C++
    - Bash
operatingsystems:
    - Android
    - macOS

further_reading:
    - resource:
        title: Arm Mali G2-Ultra NX
        link: https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx
        type: website
    - resource:
        title: How neural accelerators support mobile graphics
        link: https://newsroom.arm.com/blog/arm-mali-g2-ultra-nx-ai-native-mobile-graphics
        type: blog
    - resource:
        title: Run an INT8 MatMul graph on Mali G2-Ultra NX
        link: /learning-paths/mobile-graphics-and-gaming/nx-101/
        type: learningpath
    - resource:
        title: Arm Mali G2 Performance Counter Reference Guide
        link: https://arm-software.github.io/libGPUCounters/mali_g2_counter_reference.html
        type: documentation
    - resource:
        title: Profile Arm Neural Technology workloads with the Arm Streamline GUI
        link: /learning-paths/mobile-graphics-and-gaming/streamline-nx/
        type: learningpath
    - resource:
        title: ML SDK for Vulkan documentation
        link: https://arm.github.io/ai-ml-sdk-for-vulkan/
        type: documentation
    - resource:
        title: The Roofline performance model
        link: https://escholarship.org/uc/item/5tz795vq
        type: reference

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
