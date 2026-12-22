---
title: Conclusion
weight: 9
description: Summary, Key Takeaways and Future Work

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## What you have accomplished

Your notebook now takes one image and one question, samples three responses from Gemma 4, and selects a final answer. The attempt logs show each answer and its weight. The score summary shows how much total weight each normalized answer received, and the selected completion shows the response that represents the winning answer.

You then discovered the trade-off between accuracy and performance of running MLLMs on device. Hence, you optimized the piipeline, by managing the model's KV cache through saving and restoring the prefix state, to reduce the inference latency to make your application responsive.

You also added a switch and TTFT performance metrics measurement to compare and see how much exactly did the optimization that you implemented improved on the performance on MLLM inference. Compare the second and third attempts to see the effect of restoring it on TTFT. With optimizations like KV Cache Reuse, you learned one of many ways to improve the responsiveness of MLLM or LLM inference on device.

## Try a controlled comparison

- **Check whether weighting changes the answer.** Use the same three candidates from the notebook for a majority vote and a likelihood-weighted vote. Compare both results against a known correct answer to see whether weighting helped on that example.
- **Check whether answer extraction affects the vote.** Inspect the normalized answer for each raw completion. If two completions give equivalent answers but end up under different keys, ask the model to finish with a consistent `Final Answer:` line and check the grouped scores again.
- **Measure the cost of adding attempts.** Keep the model, input and sampling temperature fixed. Change the sample count and record the selected answer and elapsed time for the full run.
