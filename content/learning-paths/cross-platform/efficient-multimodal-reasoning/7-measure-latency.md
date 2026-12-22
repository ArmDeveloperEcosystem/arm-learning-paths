---
title: Measure the latency improvement
weight: 8
description: Compare time to first token with and without KV-cache reuse while keeping the model and sampling configuration fixed.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Measure time to first token

Time to first token (TTFT) is the time between starting an inference attempt and sampling its first output token. For a multimodal request, this includes image encoding, prompt processing, and first-token sampling.

When prefix reuse is enabled, later candidates restore the saved state and evaluate one final prompt token instead of processing the complete image and prompt again. Their TTFT should therefore be much lower. KV-cache reuse doesn't accelerate the remaining output tokens.

Use `time.perf_counter()` to measure elapsed time. Extend `PrefixCachingLlama` so the timer stops when `sample()` returns the first token:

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

## Run the baseline and cached modes

Store the TTFT for every attempt so the notebook can compare the two modes directly:

```python
timing_results = {
    "baseline": {},
    "cached": {},
}


def run_timed_mode(label, reuse_prefix):
    """Run self-consistency and record TTFT for one cache mode."""

    def generate_timed_response(messages, attempt):
        llm.start_timer()
        text, token_log_probs = generate_response(
            messages,
            attempt,
            reuse_prefix=reuse_prefix,
        )
        total_seconds = time.perf_counter() - llm.start_time

        if llm.ttft is None:
            raise RuntimeError("No output token was sampled.")

        timing_results[label][attempt] = llm.ttft
        print(
            f"{label} attempt {attempt}: "
            f"TTFT = {llm.ttft:.3f} s, "
            f"total = {total_seconds:.3f} s"
        )
        return text, token_log_probs

    try:
        return run_self_consistency(
            generate_timed_response,
            messages,
        )
    finally:
        llm.prefix_state = None
        llm.completion_args = None
        llm.capture_prefix = False


baseline_result = run_timed_mode(
    label="baseline",
    reuse_prefix=False,
)

cached_result = run_timed_mode(
    label="cached",
    reuse_prefix=True,
)
```

Keep the image, question, model, temperature, seeds, thread count, and number of candidates unchanged. The only meaningful difference between these runs is whether later candidates restore the shared prefix.

## Calculate the reduction

The first candidate processes the complete multimodal input in both modes. Compare candidates two and three, which can reuse the saved prefix:

```python
for attempt in (2, 3):
    baseline_ttft = timing_results["baseline"][attempt]
    cached_ttft = timing_results["cached"][attempt]
    reduction = 100 * (baseline_ttft - cached_ttft) / baseline_ttft

    print(
        f"Attempt {attempt}: {baseline_ttft:.3f} s -> "
        f"{cached_ttft:.3f} s ({reduction:.2f}% reduction)"
    )
    assert cached_ttft < baseline_ttft

print("TTFT validation passed for cached attempts.")
```

The expected final line is:

```output
TTFT validation passed for cached attempts.
```

For example, the following results were measured on a MacBook Pro with an M2 Pro and 16 GB of RAM:

| Attempt | KV-cache reuse off | KV-cache reuse on | TTFT reduction |
|---|---:|---:|---:|
| 1 | 14.538 s | 10.345 s | Not compared |
| 2 | 9.969 s | 0.083 s | 99.17% |
| 3 | 10.196 s | 0.047 s | 99.54% |

The first-attempt difference reflects initialization, warm-up, and runtime variation, so it isn't used to measure the cache benefit. Your values will depend on the model, image, hardware, backend, and system load.

## What you've accomplished and what's next

You measured both modes with a controlled configuration, calculated the TTFT reduction for cached candidates, and verified that reuse reduced latency. Next, you'll review the reliability result and the performance trade-off together.
