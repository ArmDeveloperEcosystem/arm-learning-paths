---
title: Reuse the KV cache between candidates
weight: 7
description: Save and restore the evaluated image-and-text prefix so later candidates avoid repeated multimodal input processing.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Avoid repeated input processing

The current implementation sends the same image, system prompt, and question through the model three times. Only the generated response needs to change. Processing the shared input from the beginning for every candidate adds avoidable latency.

During generation, the model stores attention keys and values for previously processed tokens in its key-value (KV) cache. Save the cache after the shared input has been evaluated, then restore it before generating each later candidate.

For three candidates, the optimized flow is:

1. Evaluate the image and prompt once, then save the model state.
2. Generate the first candidate.
3. Restore the saved state and generate the second candidate with a new seed.
4. Restore the same state and generate the third candidate with another seed.

This reduces three full multimodal input evaluations to one. The seeds must still differ so that the sampler can explore different responses.

![Diagram showing three response branches restoring the same cached image-and-prompt prefix#center](self-consistency-prefix-cache.jpg "KV-cache reuse for three self-consistency candidates")

The cache first contains the shared input followed by the first generated response:

```text
KV:
[image][prompt][generated token 1][generated token 2]...
               ↑
            branch point
```

Restoring the saved state returns generation to the branch point:

```text
[image][prompt]
               ↑
            branch point
```

## Implement KV cache reuse

llama-cpp-python provides two methods for saving and restoring inference state:

```python
prefix_state = llm.save_state()
llm.load_state(prefix_state)
```

Extend `Llama` so the notebook captures the state immediately after the multimodal input is evaluated and before the first response token is sampled. The response scoring and answer selection code doesn't change.

### Save and restore inference state

The important consideration is determining when to save the state.

Saving the state after a complete response has been generated would also capture the generated reasoning chain. Instead, you need to save the state immediately after the multimodal input has been evaluated.

### Capture the evaluated multimodal input

You used `create_chat_completion()` to perform multimodal inference.

This method handles both input processing and response generation. Internally, `Gemma4ChatHandler` processes the image and text input before calling `create_completion()` to begin response generation.

This provides a convenient point at which to capture the evaluated multimodal prefix.

Extend the `Llama` class by adding the following implementation to your notebook:

```python
from llama_cpp import Llama


class PrefixCachingLlama(Llama):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.prefix_state = None
        self.completion_args = None
        self.capture_prefix = False
        self.token_log_probs = []

    def sample(self, *args, **kwargs):
        # Copy only the current vocabulary row before sampling.
        logits = np.ctypeslib.as_array(
            llama_cpp.llama_get_logits_ith(self.ctx, -1),
            shape=(self.n_vocab(),),
        ).copy()
        token = super().sample(*args, **kwargs)
        self.token_log_probs.append(
            calculate_log_probability(logits, token)
        )
        return token

    def create_completion(self, *args, **kwargs):
        if self.capture_prefix:
            # The chat handler has evaluated the prompt. Sampling has yet to begin.
            self.prefix_state = self.save_state()
            # The multimodal chat handler passes the evaluated prompt to this
            # method as a keyword argument. Keep the arguments so the same
            # prompt can be used to trigger a prefix-cache match later.
            self.completion_args = kwargs.copy()
            self.capture_prefix = False

            print(f"Saved prefix: {self.n_tokens} positions")

        return super().create_completion(*args, **kwargs)
```

This class inherits the existing functionality of `Llama` and overrides its `create_completion()` method. The constructor stores the cache state on the model instance rather than sharing it between every `PrefixCachingLlama` object.

When `capture_prefix` is enabled, the overridden method saves the evaluated input state and the completion arguments before invoking the original generation method.

You can therefore capture the multimodal prefix without modifying the underlying chat handler or implementing image encoding yourself.

### Initialize the model with prefix caching support

Run this cell after defining `PrefixCachingLlama`. Close the previous model first to release its model allocations. The subclass uses `calculate_log_probability()` to score each sampled token without storing a full logit history.

```python
llm.close()
llm = PrefixCachingLlama(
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

Keep your existing model paths, chat handler and inference configuration where appropriate.

### Save the prefix during the first generation

Run this cell and the restore example that follows to inspect one cache round trip. The integrated callback later in this section handles all three candidates automatically.

```python
llm.capture_prefix = True

response = llm.create_chat_completion(
    messages=messages,
    temperature=SAMPLING_TEMPERATURE,
    seed=BASE_SEED,
    max_tokens=512,
)
```

During this call, the multimodal input is evaluated and the inference state is saved before response generation begins.

You can now reuse the saved state to generate another response from the same input.

### Restore the prefix and generate another response

Restore the saved inference state using `load_state()`:

```python
llm.load_state(llm.prefix_state)
```

Reuse the completion arguments captured during the first generation, but change the random seed:

```python
# Copy the saved settings before changing the seed.
kwargs = llm.completion_args.copy()

kwargs["temperature"] = SAMPLING_TEMPERATURE
kwargs["seed"] = BASE_SEED + 1

response = llm.create_completion(**kwargs)

print(response["choices"][0]["text"])
llm.prefix_state = None
llm.completion_args = None
```

You are now calling `create_completion()` rather than `create_chat_completion()`.

Calling `create_chat_completion()` again would invoke the multimodal chat handler, which resets the context and evaluates the image and text input again.

Calling `create_completion()` directly with the restored prefix and original arguments avoids that repeated input processing.

### Recover the next-token probability distribution

Restoring the saved inference state recovers the model memory associated with the shared multimodal input.

The model also needs valid output logits to sample the next candidate's first token.

In the version of `llama-cpp-python` used in this Learning Path, loading a saved state marks the output logits as requiring re-evaluation.

The library automatically handles this during generation:

1. Identify the matching cached input prefix.
2. Remove the final prompt token from the cached sequence.
3. Re-evaluate that token at its original position.
4. Recover the next-token logits and resume autoregressive generation.

The model recovers the required probability distribution by evaluating only the final prompt token instead of the complete multimodal input.

With verbose logging enabled, you should observe a message similar to:

```output
Llama.generate: 1087 prefix-match hit, remaining 1 prompt tokens to eval
```

The number of cached positions depends on your input. Confirm that only one prompt token remains to be evaluated.

## Integrate KV cache reuse into self-consistency

Modify the generation callback so only the first attempt calls `create_chat_completion()`. Later attempts restore the saved prefix and call `create_completion()` directly.

Replace your existing `generate_response()` function with the following:

```python
def generate_response(messages, attempt, reuse_prefix=True):
    seed = BASE_SEED + attempt - 1
    llm.token_log_probs.clear()

    if attempt == 1 or not reuse_prefix:
        llm.capture_prefix = reuse_prefix
        response = llm.create_chat_completion(
            messages=messages,
            temperature=SAMPLING_TEMPERATURE,
            seed=seed,
            max_tokens=512,
            stream=False,
        )
        text = response["choices"][0]["message"]["content"]
    else:
        if llm.prefix_state is None or llm.completion_args is None:
            raise RuntimeError("No saved prefix state is available.")
        llm.load_state(llm.prefix_state)
        kwargs = llm.completion_args.copy()
        kwargs["seed"] = seed
        # Skip the chat handler to reuse the evaluated image and text.
        response = llm.create_completion(**kwargs)
        text = response["choices"][0]["text"]

    return text, llm.token_log_probs.copy()
```

Both completion paths score the sampled tokens in the same way and return the tuple expected by `run_self_consistency()`.

Run the optimized self-consistency pipeline:

```python
try:
    selected, answer_scores, candidates = run_self_consistency(
        generate_response,
        messages,
    )

    print("\nAnswer scores:", answer_scores)
    print("Selected attempt:", selected["attempt"])
    print("\nSelected completion:\n", selected["text"])
    print("\nFinal answer:", selected["answer"])

    assert "co2" in selected["normalized_answer"], (
        "The selected answer doesn't identify the CO2 extinguisher."
    )
    print("\nValidation passed: the selected answer identifies CO2.")

finally:
    llm.prefix_state = None
    llm.completion_args = None
    llm.capture_prefix = False
```

After all attempts complete, release the saved prefix snapshot by removing its references.

The candidate text and weights can vary. Confirm that the output includes the final validation line:

```output
Validation passed: the selected answer identifies CO2.
```

## Verify the implementation

Run the self-consistency cell with `verbose=True` on the model. The two cache messages refer to different stages:

- On attempt one, `Saved prefix: 1088 positions` means the notebook captured the evaluated prompt before sampling. The library can use the live logits at this point.
- On attempts two and three, look for `prefix-match hit, remaining 1 prompt tokens to eval` in the verbose output. For a snapshot of 1,088 positions, this reports a match of 1,087 positions and one prompt token replay to refresh the logits. The position count depends on the input.

The library writes the match message to standard error. After all three attempts finish, check the cell's verbose output and, if your notebook environment routes standard error there, the Jupyter server terminal. The save message confirms snapshot capture. The match message confirms the saved prefix was reused. If you see `partial kv removal not supported`, the library reports a fallback to full prompt evaluation.

## What you've accomplished and what's next

You saved the evaluated image-and-text prefix, restored it for later candidates, and confirmed that only one prompt token needed to be evaluated again. Next, you'll compare time to first token with reuse enabled and disabled.
