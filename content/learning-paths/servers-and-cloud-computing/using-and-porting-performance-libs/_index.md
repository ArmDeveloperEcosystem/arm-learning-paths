---
title: Port applications using performance libraries from x86 to Arm

minutes_to_complete: 60

who_is_this_for: This Learning Path is for both C and C++ developers who want to migrate applications that rely on optimized performance libraries from x86 to Arm Architecture.

learning_objectives: 
    - Describe the differences between standard and performance libraries.
    - Incorporate optimized libraries. 
    - Port a basic application from x86 to AArch64. 
prerequisites:
    - Access to both an Arm and an x86-based cloud instance
    - Intermediate understanding of C++, compilers, and Linux

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:33:59Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: a3d32622aa5f87b778981d24662a4f5d1435457c70e2283851055cd60ac5866b
  summary_generated_at: '2026-12-07T22:33:59Z'
  summary_source_hash: a3d32622aa5f87b778981d24662a4f5d1435457c70e2283851055cd60ac5866b
  faq_generated_at: '2026-12-07T22:33:59Z'
  faq_source_hash: a3d32622aa5f87b778981d24662a4f5d1435457c70e2283851055cd60ac5866b
  summary: >-
    You'll move C and C++ code that uses optimized math and random-number libraries from x86 to Arm. First, you'll install
    Arm Performance Libraries and compare a standard math example with a version linked against `libamath`.
    Next, you'll examine how OpenRNG can replace Intel Vector Statistics Library calls. You'll build and
    run the examples to check the library changes on your Arm system.
  faqs:
  - question: How do I know the Arm Performance Libraries installation worked before moving on?
    answer: >-
      Build and run the basic math example to check the compiler and standard `libm` library. Then,
      build the optimized example with `libamath` and inspect its linked libraries with `ldd` to check
      Arm Performance Libraries usage.
  - question: What accuracy trade-off should I consider when switching to libamath?
    answer: >-
      You might see a slight loss of accuracy for some routines when switching from `libm` to `libamath`.
      You also need to use the supported default rounding mode: round to nearest, ties to even.
  - question: What result should I expect from the baseline math example?
    answer: >-
      The baseline `libm` example prints the exponential of a scalar value. Compare it with the optimized
      `libamath` example and inspect the dynamic links of the latter with `ldd`.
  - question: Which Intel Vector Statistics Library features can OpenRNG replace during porting?
    answer: >-
      You can use OpenRNG in place of supported Intel Vector Statistics Library random-number generators and distributions. Check the documented supported features before replacing individual
      calls.
  - question: How can I verify that the optimized example links to libamath?
    answer: >-
      Run `ldd optimized_math` after building the `libamath` version. Compare its linked libraries
      with those reported by `ldd basic_math` for the standard `libm` version.
# END generated_summary_faq

author: Kieran Hejmadi

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Performance and Architecture
platforms:
  - AWS Graviton
  - Microsoft Azure Cobalt
  - Google Axion
  - Oracle Cloud Infrastructure (OCI) Ampere Compute
armips:
    - Neoverse
tools_software_languages:
    - Arm Compiler for Linux
    - CPP
    - Runbook
operatingsystems:
    - Linux

further_reading:
    - resource:
        title: Arm Performance Library Reference Guide
        link: https://developer.arm.com/documentation/101004/latest/
        type: documentation
    - resource:
        title: Software Ecosystem Dashboard for Arm
        link: https://www.arm.com/developer-hub/ecosystem-dashboard
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
