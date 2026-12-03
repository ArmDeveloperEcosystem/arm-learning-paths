---
title: Deploy Silero VAD on Alif Ensemble E8 with ExecuTorch
description: Bring live speech detection to an Alif Ensemble E8 microphone application using ExecuTorch and Zephyr, then check its output on the board.
minutes_to_complete: 150
draft: true
cascade:
  draft: true
who_is_this_for: This Learning Path is for embedded ML developers who want to deploy streaming voice activity detection on an Alif Ensemble E8 using ExecuTorch and Zephyr.
learning_objectives:
  - Explain how Silero VAD, ExecuTorch, and Zephyr work together on an embedded microphone
  - Export a quantized model and a matching recorded-audio reference
  - Build and program validation and live microphone applications for your E8 board
  - Check numerical agreement, live speech response, and sustained audio capture
prerequisites:
  - An Alif Ensemble E8 DevKit with on-board microphones, its 480 × 800 display attached, and J-Link debug access
  - An Apple silicon Mac with Python 3.12, Git, CMake, Ninja, and a C++ build toolchain
  - Zephyr SDK 0.17.0, west, Alif Security Toolkit configured for your board, and SEGGER J-Link
  - A USB data cable and access to the board's application UART console
  - Experience with PyTorch model export, C++, and Zephyr builds
author: Usamah Zaheer
generate_summary_faq: false
rerun_summary: false
rerun_faqs: false
skilllevels: Advanced
subjects: AI/ML
armips:
  - Ethos-U
tools_software_languages:
  - ExecuTorch
  - PyTorch
  - Zephyr
  - Python
  - CMake
operatingsystems:
  - macOS
  - RTOS
further_reading:
  - resource:
      title: Deploy Silero VAD on Arm Ethos-U with ExecuTorch
      link: /learning-paths/embedded-and-microcontrollers/silero-vad-ethos-u/
      type: documentation
  - resource:
      title: Set up the Alif Ensemble E8 board
      link: /learning-paths/embedded-and-microcontrollers/alif-image-classification/board-setup/
      type: documentation
  - resource:
      title: Alif Ensemble E8 DevKit support
      link: https://alifsemi.com/support/kits/ensemble-e8devkit/
      type: website
  - resource:
      title: ExecuTorch Silero VAD export and runtime source
      link: https://github.com/pytorch/executorch/tree/12dac4aa042b66a7229e8d7d3af2bdde8c9f262f/examples/arm/silero_vad_example_ethos_u
      type: repository
  - resource:
      title: Silero VAD project
      link: https://github.com/snakers4/silero-vad
      type: repository

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
