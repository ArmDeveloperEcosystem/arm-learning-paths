---
title: Run Unity Crawler inference on RTX Spark (Windows on Arm)
description: Run a four-legged robot in Unity on Windows on Arm, trace how it turns, and verify CPU inference and walking in a native Arm64 Player.
draft: true
cascade:
    draft: true
minutes_to_complete: 55
who_is_this_for: Windows developers who want to use a game engine to simulate a robot controlled by a pretrained reinforcement learning policy.
learning_objectives:
    - Run the supplied Unity Crawler project on Windows on Arm
    - Explain how the policy turns observations into joint commands as the Crawler changes direction
    - Build a native Arm64 Windows Player
    - Verify CPU inference and walking in a fresh report and distinguish these checks from reaching a goal
prerequisites:
    - A Windows on Arm device that meets the graphics requirements for Unity
    - Unity 6000.7.1f1 ARM64 Editor with Windows ARM64 Mono Player support
    - An appropriate Unity license activated on the device
    - Familiarity with File Explorer and basic PowerShell commands
author: Odin Shen
generate_summary_faq: true
rerun_summary: false
rerun_faqs: false
shared_path: true
shared_between:
    - laptops-and-desktops
    - automotive
skilllevels: Introductory
subjects: AI/ML
armips:
    - Cortex-X
    - Cortex-A
tools_software_languages:
    - Unity
    - PowerShell
operatingsystems:
    - Windows
further_reading:
    - resource:
        title: Unity Crawler project
        link: https://github.com/odincodeshen/unity_woa_crawler_inference/tree/976467ec74489915aa17b7bb616d82140b3a1aab
        type: website
    - resource:
        title: Unity ML-Agents Toolkit
        link: https://github.com/Unity-Technologies/ml-agents
        type: website
    - resource:
        title: Unity 6.7 LTS Windows build settings
        link: https://docs.unity.com/en-us/engine/6000.7/manual/platform-specific/windows/standalone-binaries
        type: documentation
    - resource:
        title: Windows on Arm documentation
        link: https://learn.microsoft.com/en-us/windows/arm/overview
        type: documentation
### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
