---
title: Evaluate Inference Performance
weight: 8
description: Understand and compare performance metrics, specifically Time To First Token (TTFT)

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Understand Time to First Token (TTFT)
Time to First Token (TTFT) measures the elapsed time between the start of an inference attempt and the sampling of its first output token.

For multimodal inference, this includes image encoding, text prefill and first-token sampling.

When reusing a cached input prefix, subsequent attempts restore the saved inference state and re-evaluate the final prompt token instead of repeating the entire multimodal input evaluation.

## Implement TTFT Measurement
Use Python's `time.perf_counter()` function to measure elapsed time. Start the timer before each generation attempt and record the elapsed time immediately after the first token is sampled. This ensures that the measurement includes the overhead of both multimodal input evaluation and prefix state management.

Add a timing subclass to the notebook. It uses the prefix caching and per-token scoring from the previous section.

```python
import time


class TimedPrefixCachingLlama(PrefixCachingLlama):
    def start_timer(self):
        self.start_time = time.perf_counter()
        self.ttft = None

    def sample(self, *args, **kwargs):
        token = super().sample(*args, **kwargs)
        if self.ttft is None:
            self.ttft = time.perf_counter() - self.start_time
        return token
```

Close the previous model and recreate it with the timing subclass:

```python
llm.close()
llm = TimedPrefixCachingLlama(
    model_path="gemma-4-E2B-it-Q4_0.gguf",
    chat_handler=chat_handler,
    chat_format="gemma",
    n_batch=128,
    n_ctx=4096,
    n_threads=8,
    logits_all=False,
    verbose=True,
)
```

Use the timed callback to run the same pipeline in both modes. TTFT includes scoring the first sampled token.

```python
USE_KV_CACHE_REUSE = False


def generate_timed_response(messages, attempt):
    llm.start_timer()
    text, token_log_probs = generate_response(
        messages, attempt, reuse_prefix=USE_KV_CACHE_REUSE
    )
    total_seconds = time.perf_counter() - llm.start_time

    if llm.ttft is None:
        print(f"Attempt {attempt}: No token sampled")
    else:
        print(f"Attempt {attempt}: TTFT = {llm.ttft:.3f} s")
    print(f"Total generation time: {total_seconds:.3f} s")
    return text, token_log_probs


try:
    selected, answer_scores, candidates = run_self_consistency(
        generate_timed_response, messages
    )
finally:
    llm.prefix_state = None
    llm.completion_args = None
    llm.capture_prefix = False
```

## Compare the results

After the baseline run, set `USE_KV_CACHE_REUSE = True` and rerun the timing cell. Keep the input image, question, model, sampling temperature, random seeds and number of generation attempts consistent across both runs.

Observe the TTFT reported for each generation attempt.

With KV cache reuse enabled, you should observe a reduction in TTFT for the **second** and **third** reasoning chains, as the previously evaluated multimodal input is restored rather than processed again.

Note that KV cache reuse reduces redundant input processing rather than accelerating autoregressive decoding. Each reasoning chain still needs to generate its own response tokens. 

For example, the following results were obtained after running on Macbook M2 Pro with 16GB RAM:
| Attempt | TTFT (KV Cache Reuse OFF) | TTFT (KV Cache Reuse ON) | TTFT Reduction |
|---|---:|---:|---:|
| Attempt 1 | 14.538 s | 10.345 s | - |
| Attempt 2 | 9.969 s | 0.083 s | 99.17% |
| Attempt 3 | 10.196 s | 0.047 s | 99.54% |

The first attempt includes multimodal input evaluation in both configurations. Differences in first-attempt latency can arise from initialization, warm-up and runtime variability. Focus on the second and third attempts when evaluating the benefit of KV cache reuse.

**The actual performance improvement depends on the model, input size, hardware and prefix state management overhead.**

### Explore the accuracy–performance trade-off

Experiment with different input images, sampling temperatures and numbers of self-consistency attempts. Observe how these configurations affect the generated answers, reasoning chain lengths and inference performance. When comparing different configurations, keep the model, quantization level, input, thread count and sampling settings consistent wherever possible.

Performance measurements may vary depending on the target hardware, model architecture, input size, runtime conditions and available hardware acceleration. The objective is not to reproduce a specific throughput figure, but to understand the performance characteristics of the reasoning techniques on your target device.

## What you've accomplished and what's next

In the previous section, you learned how to reduce inference latency through KV cache management. In this section, you measured and displayed the TTFT metric to see a tangible difference with and without KV cache reuse. TTFT is one of many metrics used to evaluate the inference latency of a MLLM/ LLM. Not only did you improve the performance, but you also learned how to measure the improvement. 
