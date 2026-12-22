---
title: "Measure INT8 Conv2D throughput on Arm Mali G2-Ultra NX"
description: Estimate a device-specific INT8 peak, build a dense Conv2D benchmark, and measure effective throughput on an Android phone with Arm Mali G2-Ultra NX.

draft: true
cascade:
    draft: true

minutes_to_complete: 120

who_is_this_for: "GPU and ML developers who want to measure dense INT8 Conv2D throughput on Arm Mali G2-Ultra NX and understand how accelerator design, clock frequency, and data reuse affect the result."

learning_objectives:
    - Calculate a device-specific INT8 peak estimate from the number of neural accelerators, MAC rate, and accelerator clock frequency.
    - Use a roofline model to reason about Conv2D compute throughput and memory traffic.
    - Build, deploy, and measure a dense INT8 Conv2D benchmark on an Android phone.
    - Validate the benchmark output and distinguish effective Conv2D throughput from end-to-end application latency.

prerequisites:
    - A host computer that supports the [ML SDK Model Converter](https://pypi.org/project/ai-ml-sdk-model-converter/)
    - An Arm64 Android phone with the [Arm Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) GPU
    - Familiarity with the TOSA-to-VGF workflow. If this workflow is new to you, first complete [Run an INT8 MatMul graph on Mali G2-Ultra NX](../nx-101/)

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
    - Linux
    - macOS
    - Windows

further_reading:
    - resource:
        title: Arm Mali G2-Ultra NX
        link: https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx
        type: website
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
        title: The Roofline performance model
        link: https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-134.html
        type: reference
### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---
