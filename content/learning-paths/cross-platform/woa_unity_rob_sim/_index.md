---
title: Robot Pick-and-Place Simulation with Unity on RTX Spark (Windows on Arm)
description: Run a supplied Unity robot workcell, build a native Arm64 Windows application, and inspect its simulation verification report.
draft: true
cascade:
    draft: true
minutes_to_complete: 45
who_is_this_for: Developers familiar with Windows who want to run and verify a simple robotics simulation with Unity on Windows on Arm.
learning_objectives:
    - Open and run the supplied Unity robot workcell on Windows on Arm
    - Explain how waypoint control, inverse kinematics, and cargo physics produce the transfer
    - Build and launch a native Arm64 Windows Player
    - Inspect a fresh report to verify native execution and the transfer result
prerequisites:
    - A Windows on Arm device with a graphics configuration suitable for Unity
    - Unity 6000.7.1f1 LTS ARM64 Editor with Windows ARM64 Mono Player support installed
    - An appropriate Unity license activated on the development device
    - Familiarity with File Explorer and basic PowerShell use
author: Odin Shen
generate_summary_faq: true
rerun_summary: false
rerun_faqs: false
shared_path: true
shared_between:
    - laptops-and-desktops
skilllevels: Introductory
subjects: Migration to Arm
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
        title: GUI workflow confirmation and validation evidence
        link: https://github.com/odincodeshen/unity_woa_robot_workcell/blob/6cdd0bd99dce3f0c8be834fdcbed4f45c517f061/docs/VALIDATION.md#owner-confirmed-gui-workflow
        type: documentation
    - resource:
        title: Unity robot workcell source at the tutorial revision
        link: https://github.com/odincodeshen/unity_woa_robot_workcell/tree/2f7c81faa8206083d75037162c432f1d2f240592
        type: website
    - resource:
        title: Unity 6.7 LTS system requirements
        link: https://docs.unity.com/en-us/engine/6000.7/manual/get-started/install-and-upgrade/getting-started-installing-unity/system-requirements
        type: documentation
    - resource:
        title: Unity 6.7 Windows build settings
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
