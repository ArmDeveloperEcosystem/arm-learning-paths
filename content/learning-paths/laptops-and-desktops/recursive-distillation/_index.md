---
title: Recursive Distillation Lowers Perplexity
description: Compare 3-bit and 4-bit Qwen3-VL models on Apple silicon using held-out text, photographs and documents. Decide which model to deploy.
minutes_to_complete: 90
who_is_this_for: Developers evaluating quantized vision-language models on Apple silicon.
learning_objectives:
  - Shrink language and vision models with recursive distillation. Compare next-token perplexity at 3 and 4 bits, then check frame time and distance error for Apple’s Depth Pro 2 S.
  - Score the same image questions for two quantized models.
  - Train a successor using a teacher and a frozen copy of the previous student.
  - Check whether a text improvement carries over to image answers.
  - Compare perplexity with word error rate on speech from new speakers.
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
      title: Recursive Distillation Lowers Perplexity (PDF)
      link: https://github.com/inspiredlabs/recursive-distillation/blob/main/recursive-distillation.pdf
      type: website
  - resource:
      title: Recursive distillation example and validation record
      link: https://github.com/inspiredlabs/recursive-distillation
      type: website
  - resource:
      title: "Cohere Transcribe 2 Nano · Recursive Distillation"
      link: https://huggingface.co/inspiredlabs/Cohere-Transcribe-2-Nano-532MB-Comparison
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
show_intro_content: true
---

[Apple’s Depth Pro 2 S](https://huggingface.co/apple/DepthPro2-S) estimates distance from one image. We made it smaller and seven milliseconds faster within a preset accuracy limit. You can use the same test for any model. Decide what you can afford to lose, shrink the model and grade it on examples it hasn’t seen.

{{< fullscreen-iframe src="https://svelte.dev/playground/13819d77c55f4b97b2ab021bc275cfb2/embed?output-only&version=5.61.1" title="Depth Pro 2 S · Recursive Distillation — live depth estimation in WebGPU" height="520px" border="0" >}}

Look at the astronaut’s shoulder against the space shuttle. Green marks what’s close and purple marks what’s farther away. [Open the Svelte Playground](https://svelte.dev/playground/13819d77c55f4b97b2ab021bc275cfb2) to inspect the code or try your camera. The demo uses WebGPU and downloads [42.25 MB of weights](https://huggingface.co/inspiredlabs/DepthPro2-S).

Apple’s original depth checkpoint weighs 97.3 MB. Exporting the weights for the browser brought it down to 48.74 MB. Narrowing the network and retraining it brought it down to 42.25 MB. Across 287 frames, the model’s mean absolute relative error against LiDAR rose **1.7%**, within our 5% limit.

How do you teach a smaller model to predict the next word instead of the distance to a wall? You’ll apply the same method to a 3-bit language model, measure its perplexity and check whether it can still read a code in a photograph.

For [Cohere Transcribe 2 Nano](https://huggingface.co/inspiredlabs/Cohere-Transcribe-2-Nano-532MB-Comparison), storing the weights took **41.67% less space**. You’ll compare English read speech with 9,911 recordings in 14 languages and see when a lower perplexity score helps the listener.

Read the [Recursive Distillation Lowers Perplexity (PDF)](https://github.com/inspiredlabs/recursive-distillation/blob/main/recursive-distillation.pdf) to compare the depth, language, speech and control experiments and see how to test a model before release.
