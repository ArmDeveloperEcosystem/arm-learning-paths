---
title: Get started with microcontrollers on Arm

description: Learn where Arm architecture is used in microcontrollers and discover microcontroller hardware options for software development on Arm Cortex-M processors.

minutes_to_complete: 10

who_is_this_for: This is an introductory topic for software developers working on microcontroller applications and new to the Arm architecture.

learning_objectives:
    - Understand where the Arm architecture is used in microcontrollers.
    - Find microcontroller hardware to use for software development.

prerequisites:
    - None

# START generated_summary_faq
generated_summary_faq:
  template_version: summary-faq-v3
  generated_at: '2026-12-07T22:29:06Z'
  generator: ai
  ai_assisted: true
  ai_review_required: true
  model: gpt-5
  prompt_template: summary-faq-v3
  source_hash: 17e55a7e4f657982404b38c64622f25ba0dda561195a1d3ca9c33f75e93d8084
  summary_generated_at: '2026-12-07T22:29:06Z'
  summary_source_hash: 17e55a7e4f657982404b38c64622f25ba0dda561195a1d3ca9c33f75e93d8084
  faq_generated_at: '2026-12-07T22:29:06Z'
  faq_source_hash: 17e55a7e4f657982404b38c64622f25ba0dda561195a1d3ca9c33f75e93d8084
  summary: >-
    You'll explore where Arm Cortex-M microcontrollers are used and how to find hardware for development.
    You'll start with performance and power options and the software ecosystem, including CMSIS and
    RTOS support. Then, you'll compare evaluation boards for prototyping with compact boards or modules
    for products. You'll use Arm device and board databases to find candidates. Finally, you'll learn about
    books and training for deeper Cortex-M development.
  faqs:
  - question: How do I choose between an evaluation board and a smaller board or module?
    answer: >-
      Use an evaluation board for early software development, prototyping, and demonstrations.
      Choose an edge computing board, module, or single board computer when you need a compact
      board to integrate into a final product.
  - question: Where can I find a list of Cortex-M devices and development boards?
    answer: >-
      Search the Keil MDK device database for supported Cortex-M devices. Use the Keil
      development board database to find boards and example projects.
  - question: Where can I buy a Cortex-M development board?
    answer: >-
      You can buy boards directly from vendors or through distributors such as DigiKey, Mouser,
      Arrow, and Avnet. Other board vendors include Adafruit, SparkFun, and Arduino.
  - question: What should I focus on when migrating an application from another architecture?
    answer: >-
      Understand the range of Cortex‑M performance and power alternatives,
      and identify appropriate hardware categories. Then, consult the listed books and Arm on‑demand
      training to plan software details for your migration.
  - question: How does CMSIS help with Cortex-M development?
    answer: >-
      CMSIS provides a vendor-independent abstraction layer for Arm microcontrollers. You can use it
      to reuse software across devices and reduce the learning curve for Cortex-M development.
# END generated_summary_faq

author: Jason Andrews

generate_summary_faq: false
rerun_summary: false
rerun_faqs: false

### Tags
skilllevels: Introductory
subjects: Performance and Architecture
armips:
    - Cortex-M
    - Cortex-A
    - Ethos-U
operatingsystems:
    - Baremetal
    - RTOS
tools_software_languages:

further_reading:
    - resource:
        title: Raspberry Pi Pico
        link: https://www.raspberrypi.com/products/raspberry-pi-pico/
        type: website
    - resource:
        title: BBC micro:bit
        link: https://microbit.org/
        type: website

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1                       # _index.md always has weight of 1 to order correctly
layout: "learningpathall"       # All files under learning paths have this same wrapper
learning_path_main_page: "yes"  # This should be surfaced when looking for related content. Only set for _index.md of learning path content.
---
