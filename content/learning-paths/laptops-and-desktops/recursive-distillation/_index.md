---
title: Recursive Distillation
description: Test whether a smaller Qwen3-VL-2B model retains text and image quality after recursive distillation on an Arm-based Mac.
minutes_to_complete: 90
who_is_this_for: Developers testing whether knowledge transfer improves a smaller quantized model on an Arm-based Mac.
learning_objectives:
  - Establish an unmodified quantized-student baseline on held-out text.
  - Train a bounded LoRA successor from a stronger teacher and a previous student.
  - Compare image-conditioned answers from the student, uncut control, and teacher.
  - Apply predeclared quality gates before replacing an application model.
prerequisites:
  - An Apple silicon Mac with at least 16 GB of unified memory and 8 GB of free disk space for the example checkpoints.
  - Python with MLX, MLX LM, MLX-VLM, and access to Hugging Face models.
  - Separate training and held-out text corpora.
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

Can a 3-bit vision-language model recover text quality without giving up its ability to read an image? On an M4 Mac, a small LoRA adapter reduced held-out text perplexity by 6.16% from the prior 3-bit student. It did not improve an eight-image check: both 3-bit versions missed the same two printed codes that the 4-bit teacher read. In this Learning Path, you will measure the text and image paths separately, then use both results to decide which model to keep.
