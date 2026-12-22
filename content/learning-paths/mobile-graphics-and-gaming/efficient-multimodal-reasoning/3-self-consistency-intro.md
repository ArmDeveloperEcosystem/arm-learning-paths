---
title: Self-Consistency
weight: 4
description: The theory of self-consistency

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## What is self-consistency? 

![Self-Consistency generating multiple independent chains and final answers from the same input#center](SelfConsistencyLP_Diagram.jpg "Self-Consistency generating multiple independent chains and final answers from the same input")

Self-consistency is a test-time inference technique that can improve the reasoning accuracy of language models without requiring additional model training. Instead of relying on a single generated response, self-consistency samples multiple independent reasoning chains from the same input. This is done through non-zero sampling temperature and different random seeds. Each reasoning chain produces a final answer, which is then aggregated with the answers from the other chains.

Conventional self-consistency uses majority voting to select the most frequently occurring answer. In this Learning Path, you extend this approach by weighting each response using the response likelihood, which you will be implementing its calculation in the next section.

Read academic paper of the conventional Self-Consistency technique: [Self-Consistency Improves Chain of Thought Reasoning in Language Models](https://arxiv.org/abs/2203.11171) 

Combining visual Chain-of-Thought prompting, Self-Consistency and response-probability weighting, our hybrid approach increased [VRC-Bench](https://huggingface.co/datasets/omkarthawakar/VRC-Bench) accuracy from **42.51% to 51.40%**. It generates three independent reasoning paths using a non-zero sampling temperature and different random seeds. Rather than relying solely on conventional majority voting, candidate responses are weighted using length-normalized likelihood scores derived from their token-level log probabilities.

We ran [Gemma 4 E2B Q4_0](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/blob/main/gemma-4-E2B-it-Q4_0.gguf) and its complementary projector [mmproj-F16](https://huggingface.co/unsloth/gemma-4-E2B-it-GGUF/blob/main/mmproj-F16.gguf) against [VRC-Bench](https://huggingface.co/datasets/omkarthawakar/VRC-Bench), on Lenovo Desktop and NVIDIA Spark DGX with CPU-only (128GB RAM). The default baseline prompt was an empty string, using only example questions from the dataset. The default temperature was 0.0. Decoding Budget was 8192 tokens, context size was 16384 tokens, and evaluations were run on 8 threads. This learning path demonstrates the implementation using a single example, with a smaller context window and generation budget than the VRC-Bench benchmark evaluation.

For self-consistency, the temperature was set to 0.5, and the same system prompt was applied to each of the candidate generation: 

```txt
You are a visual step-by-step instructor.

Determine:
GOAL: what the user is trying to achieve.
NOW: the physical state visible in the latest image.
NEXT: the single immediate physical change needed to move NOW toward GOAL.

The latest image overrides earlier visual states. Do not repeat completed steps.

VALIDATION OVERRIDES NEXT-STEP INSTRUCTIONS:
When the user asks whether an object, interpretation, or action is correct:
1. Decide whether it is correct.
2. If correct, confirm it, then optionally give the next step.
3. If incorrect, identify the mistake and stop. 
Never interpret the question itself as confirmation.

If the user shows or describes an attempted action, verify it against the previous instruction and latest image before continuing. If it is wrong, correct the specific mistake first.

If you can visually identify the part needed for NEXT, give one instruction specifying the visible part, where it is, and how to manipulate it.

Do not merely say to remove, open, replace, connect, or adjust something. Do not rely on generic knowledge about how similar objects usually work.

Never tell the user to “look for,” “check for,” or “try” a possible mechanism. If you cannot identify the actionable part in the current image, ask for one specific view that would reveal it.

Do not guess. Give only the next step in 1–2 short sentences.
```
This is an example of visual chain-of-thought system prompting technique, which encourages the model to generate intermediate reasoning steps, using visual evidence, before generating the final answer.

The rest of the configurations remain the same as default.

## What you've learned and what's next

You can now explain how self-consistency generates several reasoning chains for one image and question, and how majority voting and likelihood-weighted voting can select different answers. In the next section, you'll calculate the likelihood weight that each chain contributes to its answer.
