---
title: Get started with Arm mobile hardware

minutes_to_complete: 5

who_is_this_for: Developers new to the Arm architecture and looking for mobile hardware.

learning_objectives:
    - Find mobile hardware to use for software development.

prerequisites:
    - None

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:29:42Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 27ef51c0933cf8c6df7169c18d9564a7c8142567d141ffef7cd6652899234980
  summary_generated_at: '2026-12-07T22:29:42Z'
  summary_source_hash: 27ef51c0933cf8c6df7169c18d9564a7c8142567d141ffef7cd6652899234980
  faq_generated_at: '2026-12-07T22:29:42Z'
  faq_source_hash: 27ef51c0933cf8c6df7169c18d9564a7c8142567d141ffef7cd6652899234980
  summary: >-
    You'll choose Arm-based mobile hardware with performance analysis in mind. First, you'll check device
    specifications for an Arm-based CPU and a Mali or Immortalis GPU. Then, you'll see how the CPU and GPU
    affect the profiling data that's available to you. You'll learn which Mali generations support
    graphics profiling. You'll also identify where to find devices that are confirmed to work with Arm Performance Studio
    for Mobile.
  faqs:
  - question: How do I check if a phone uses an Arm-based CPU?
    answer: >-
      Check the specifications of the phone for its CPU architecture. Almost all modern smartphones use
      Arm-based CPUs, but you should confirm the processor in the device that you plan to use.
  - question: How do I know whether my phone uses an Arm Mali or Arm Immortalis design GPU?
    answer: >-
      Check the GPU details in the device specifications for the Mali or Immortalis name.
  - question: Why does the choice of device affect how much performance analysis I can do?
    answer: >-
      You can access different performance data and counters depending on the CPU and GPU of your device,
      so the depth of your analysis varies by device.
  - question: How do I find a device that's supported by Arm Performance Studio for Mobile?
    answer: >-
      Check the Arm supported-device list for devices confirmed to work well with Arm Performance
      Studio for Mobile. For graphics profiling, choose a device with a Mali-T700 series GPU or
      later. Mali-400 and Mali-T600 series GPUs aren't supported for graphics profiling.
  - question: Which performance counters can I use with an Arm-designed processor?
    answer: >-
      You can access the full list of performance counters specified in the technical
      reference manual of the processor. With other vendor implementations, only architecturally defined counters
      are guaranteed.
# END generated_summary_faq

author: Jason Andrews

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Performance and Architecture
armips:
    - Cortex-A
    - Mali
    - Immortalis
operatingsystems:
    - Android
tools_software_languages:

further_reading:
    - resource:
        title: Android for Developers
        link: https://developer.android.com/ 
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---

