---
title: Deploy MobileSAM on Alif Ensemble E8 with ExecuTorch
description: Bring MobileSAM segmentation to an Alif Ensemble E8 camera application using ExecuTorch and Zephyr, then check inference on the board.
minutes_to_complete: 120
draft: true
cascade:
  draft: true
who_is_this_for: This Learning Path is for embedded ML developers who want to deploy live MobileSAM segmentation on an Alif Ensemble E8 using ExecuTorch and Zephyr.
learning_objectives:
  - Explain how MobileSAM, ExecuTorch, and Zephyr work together on an embedded camera
  - Export a quantized MobileSAM model for the board's NPU
  - Build and program a camera application with its matching model
  - Check live inference and assess the quality of the segmentation masks
prerequisites:
  - An Alif Ensemble E8 DevKit with its MT9M114 camera, external flash, and J-Link debug access
  - Experience with PyTorch model export, C++, and Zephyr builds
  - An Apple silicon Mac with Python 3.12, Git, CMake, Ninja, and a C++ build toolchain
  - Zephyr SDK 0.17.0, west, Alif Security Toolkit, SEGGER J-Link, and Expect
  - A USB data cable and access to the board's application UART console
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
  - MobileSAM
  - Zephyr
  - Python
  - CMake
operatingsystems:
  - macOS
  - RTOS
further_reading:
  - resource:
      title: Run MobileSAM prompt segmentation on Arm Ethos-U85 with ExecuTorch
      link: /learning-paths/embedded-and-microcontrollers/deploy-mobilesam-on-ethos-u/
      type: documentation
  - resource:
      title: Set up the Alif Ensemble E8 board
      link: /learning-paths/embedded-and-microcontrollers/alif-image-classification/board-setup/
      type: documentation
  - resource:
      title: Alif Ensemble E8 DevKit support page
      link: https://alifsemi.com/support/kits/ensemble-e8devkit/
      type: website
  - resource:
      title: ExecuTorch Arm Ethos-U backend documentation
      link: https://docs.pytorch.org/executorch/stable/embedded-arm-ethos-u.html
      type: documentation
  - resource:
      title: MobileSAM source repository
      link: https://github.com/ChaoningZhang/MobileSAM
      type: repository

### FIXED, DO NOT MODIFY
# ================================================================================
weight: 1
layout: learningpathall
learning_path_main_page: "yes"
---
