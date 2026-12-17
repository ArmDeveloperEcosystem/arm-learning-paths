---
title: Recursive Distillation
description: Validate recursive distillation between quantized Qwen3-VL-2B models on an Arm-based Mac using held-out perplexity and an application load test.
minutes_to_complete: 90
who_is_this_for: Developers testing whether knowledge transfer improves a smaller quantized model on an Arm-based Mac.
learning_objectives:
  - Establish an unmodified quantized-student baseline on held-out text.
  - Train a bounded LoRA successor from a stronger teacher and a previous student.
  - Apply a predeclared quality gate and verify the adapter in an application.
prerequisites:
  - An Apple silicon Mac with at least 16 GB of unified memory and 8 GB of free disk space for the example checkpoints.
  - Python with MLX, MLX LM, and Hugging Face model access.
  - Separate training and held-out text corpora and a working local application that loads MLX adapters.
author: Scott Phillips
generate_summary_faq: false
rerun_summary: false
rerun_faqs: false
skilllevels: Advanced
subjects: AI/ML
armips: []
operatingsystems:
  - macOS
tools_software_languages:
  - Python
  - MLX
  - MLX LM
  - Hugging Face
further_reading:
  - resource:
      title: Recursive distillation example and validation record
      link: https://github.com/inspiredlabs/recursive-distillation
      type: website
  - resource:
      title: MLX LM repository
      link: https://github.com/ml-explore/mlx-lm
      type: website
  - resource:
      title: Qwen3-VL-2B-Instruct-4bit model card
      link: https://huggingface.co/mlx-community/Qwen3-VL-2B-Instruct-4bit
      type: website
  - resource:
      title: Qwen3-VL-2B-Instruct-3bit model card
      link: https://huggingface.co/mlx-community/Qwen3-VL-2B-Instruct-3bit
      type: website
weight: 1
layout: "learningpathall"
learning_path_main_page: "yes"
---

This Learning Path validates recursive distillation of quantized Qwen3-VL-2B checkpoints on Apple silicon. You will define a held-out quality gate before training, compare each adapter with the same unmodified control, and check that the chosen adapter loads in the target application. The example uses text perplexity; image understanding and complete application quality need separate evaluation.
