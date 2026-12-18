---
title: Recursive Distillation
description: Compare 3-bit and 4-bit Qwen3-VL models on Apple silicon using held-out text, photographs and documents. Decide which model to deploy.
minutes_to_complete: 90
who_is_this_for: Developers evaluating quantized vision-language models on Apple silicon.
learning_objectives:
  - Score the same image questions for two quantized models.
  - Train a successor using a teacher and a frozen copy of the previous student.
  - Check whether a text improvement carries over to image answers.
  - Decide which model to keep for your workload.
prerequisites:
  - Git and Python 3.11 or later to inspect the recorded answers.
  - An Apple silicon Mac with 16 GB of unified memory and 8 GB of free disk space for the training exercise.
  - Two separate collections of Markdown files for training and evaluation.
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
  - MLX-VLM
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

**Recursive Distillation — for smaller, faster edge inference.**

Two folders in a model cache differ by 205 MiB. Both models can answer questions about a photograph. How would you know if you deleted the wrong one?

Start with the saved answers and a white image. You can check the results with Python alone. Then, on an Apple silicon Mac, train two generations of a smaller model and measure how quickly each one gives you an answer you can use.
