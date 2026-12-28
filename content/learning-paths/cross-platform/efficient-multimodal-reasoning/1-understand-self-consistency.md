---
title: Understand why one response isn't enough
weight: 2
description: Learn how weighted self-consistency combines several multimodal responses to select a more reliable final answer.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Understand the problem

A multimodal language model can produce different answers when you ask the same question about the same image more than once. Sampling introduces this variation: a nonzero temperature allows the model to choose among several likely next tokens instead of always choosing the highest-scoring token.

Relying on one response can therefore make an application sensitive to a single weak reasoning path. *Self-consistency* uses the variation instead. It generates several candidate responses from the same input, extracts each final answer, and selects the answer supported by the candidates.

![Diagram showing one image and question producing several reasoning chains that are combined into a final answer#center](self-consistency-lp-diagram.jpg "Self-consistency combines several reasoning chains into one answer")

Conventional self-consistency uses majority voting. If two of three candidates give the same answer, that answer wins. This Learning Path adds a confidence weight to each candidate. A candidate contributes more weight when the model assigned higher probabilities to its generated tokens.

The weight is not a calibrated probability that the answer is correct. It is a way to compare how confidently the model generated each candidate.

## Balance reliability and latency

Generating several candidates adds work. A multimodal model would normally process the same image and question again for every candidate. Later in this Learning Path, you'll save the evaluated input in the model's key-value (KV) cache and restore it before generating the next candidate. This avoids repeating most of the expensive image and prompt processing.

The complete workflow is:

1. Run the same image and question three times with different random seeds.
2. Require every response to end with a consistent `Final Answer:` line.
3. Calculate a length-normalized confidence weight for each response.
4. Combine the weights for candidates with the same final answer.
5. Reuse the evaluated input and measure the change in time to first token.

This technique came from work on a multi-step visual instructor application for Android. The notebook focuses on the general algorithm and you can apply the same algorithm in an on-device application and evaluate hardware acceleration separately.

## Review the evaluation that motivated the technique

An example evaluation used [Gemma 4 E2B Q4_0](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/blob/0314792d7f1f7e229411f620751375812bb9faf2/gemma-4-E2B-it-Q4_0.gguf), its [mmproj-F16 vision projector](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/blob/0314792d7f1f7e229411f620751375812bb9faf2/mmproj-F16.gguf), and the [VRC-Bench dataset](https://huggingface.co/datasets/omkarthawakar/VRC-Bench). Response-probability-weighted self-consistency increased measured accuracy from 42.51% for the baseline configuration to 51.40%.

The evaluation generated three candidates with a sampling temperature of `0.5` and a different random seed for each candidate. It used a context size of 16,384 tokens, a generation limit of 8,192 tokens, and eight CPU threads. CPU-only runs were performed on a Lenovo desktop and an NVIDIA DGX Spark, each with 128 GB of RAM.

These results can be seen as context for the technique. The worked example uses one image, a smaller context, and a smaller generation limit. It validates the implementation rather than reproducing the full VRC-Bench evaluation.

For background on the two selection methods, see [Self-Consistency Improves Chain of Thought Reasoning in Language Models](https://arxiv.org/abs/2203.11171) and [Confidence Improves Self-Consistency in LLMs](https://arxiv.org/abs/2502.06233).

## What you've learned and what's next

You can now explain why one sampled response might be unreliable, how weighted self-consistency combines several candidates, and why reusing the shared input matters for local inference. Next, you'll prepare a notebook and download the model files used in the worked example.
