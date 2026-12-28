---
title: Conclusion
weight: 9
description: Review the reliability and latency results and identify the next steps for an on-device implementation.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## What you have accomplished

Your notebook now takes one image and one question, samples three responses from Gemma 4, and selects a final answer. The attempt logs show each answer and its weight. The score summary shows how much total weight each normalized answer received, and the selected completion shows the response that represents the winning answer.

You then explored the trade-off between accuracy and performance when running MLLMs on-device. You optimized the pipeline by saving and restoring the model's KV-cache prefix state, reducing inference latency to make your application more responsive.

You also added a switch and TTFT measurement to compare MLLM inference with and without the optimization. Compare the second and third attempts to see how restoring the cache affects TTFT. With optimizations such as KV-cache reuse, you learned one way to improve the responsiveness of MLLM or LLM inference on-device.

Weighted self-consistency can make a response more robust when several independently sampled candidates support the same conclusion. It also increases generation work because every candidate still produces its own output tokens. A higher model confidence weight does not guarantee factual correctness, so use a known answer, labeled evaluation set, or application-specific check when you evaluate the technique with new inputs.

## Try a controlled comparison

- **Check whether weighting changes the answer.** Use the same three candidates from the notebook for a majority vote and a likelihood-weighted vote. Compare both results against a known correct answer to see whether weighting helped on that example.
- **Check whether answer extraction affects the vote.** Inspect the normalized answer for each raw completion. If two completions give equivalent answers but end up under different keys, ask the model to finish with a consistent `Final Answer:` line and check the grouped scores again.
- **Measure the cost of adding attempts.** Keep the model, input, and sampling temperature fixed. Change the sample count and record the selected answer and elapsed time for the full run.
