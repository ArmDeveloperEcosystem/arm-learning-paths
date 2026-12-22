---
title: Optimisation - KV Cache Reuse
weight: 7
description: Optimise the implementation of self-consistency, by reusing KV Cache of the same input image and message

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Computational overhead of self-consistency

Although self-consistency can improve visual reasoning accuracy, generating multiple reasoning chains introduces additional computational overhead.

In the current implementation, each generation attempt processes the same multimodal input, including the image, system prompt and user question. Repeating this input processing is redundant because all reasoning chains share the same initial input.

## Understand KV cache reuse

During autoregressive inference, the model stores previously computed attention keys and values in the key-value (KV) cache. This allows the model to reuse previously computed attention information when generating subsequent tokens.

Since all reasoning chains in self-consistency share the same input, they can also reuse the KV cache associated with this common input prefix.

For three independent reasoning chains, the process is as follows:

1. Evaluate the multimodal input and save the inference state before generating the first response token.
2. Generate the first reasoning chain.
3. Restore the saved input prefix and generate the second reasoning chain.
4. Restore the same prefix again and generate the third reasoning chain.

This reduces the number of full multimodal input evaluations from three to one.

Note that all three reasoning chains should start from the same evaluated input context. However, use different random seeds to allow the sampler to explore different reasoning paths.

The implementation overview:

![KV Cache Reuse Illustration#center](SelfConsistency_PrefixCache.jpg "How KV cache reuse works with self-consistency")

1. After the first attempt, you will have something like:
```
KV:

[image][prompt][generated token 1][generated token 2]...
               ↑
            branch point
```
2. Attempt 2 needs to start exactly here:
```
[image][prompt]
               ↑
            branch point
```
3. Repeat for Attempt 3

All three self-consistency attempts should start from the exact same probability distribution.

But most importantly, we will need to ensure the sampler state are not identical, otherwise all 3 generation attempts would be identical and not independent, forfeiting the purpose of self-consistency.

## Implement KV cache reuse


To implement KV cache reuse, you will use two inference state methods. This example shows the API calls. The subclass below manages the snapshot when you run the notebook:

```python
prefix_state = llm.save_state() # captures the current inference state, including the model's cached memory and Python-side inference bookkeeping.

llm.load_state(prefix_state) # restores a previously saved state, allowing inference to resume from that point.
```

You will also extend the `Llama` class to capture the inference state immediately after multimodal input evaluation but before autoregressive generation begins.

The implementation consists of the following steps:

1. Create a subclass of `Llama` and override the `create_completion()` method.
2. Capture and save the evaluated multimodal input prefix during the first generation attempt.
3. Restore the saved prefix for subsequent generation attempts, bypassing repeated image encoding and text prefill.
4. Preserve independent sampling across reasoning chains by using different random seeds while maintaining the same sampling temperature.
5. Integrate prefix state management into the existing self-consistency pipeline.

By the end of this section, your implementation will generate multiple independent reasoning chains while evaluating the shared multimodal input only once, apart from the final prompt token replay required to recover the next-token logits.

The response probability calculation and weighted answer selection implemented in the previous sections remain unchanged.

### 1. Save and restore inference state

The important consideration is determining when to save the state.

Saving the state after a complete response has been generated would also capture the generated reasoning chain. Instead, you need to save the state immediately after the multimodal input has been evaluated.

### 2. Capture the evaluated multimodal input

In the previous sections, you used the `create_chat_completion()` method to perform multimodal inference.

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
        self.token_log_probs.append(calculateLogProbability(logits, token))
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

### 3. Initialize the model with prefix caching support

Run this cell after defining `PrefixCachingLlama`. Close the previous model first to release its native allocations. The subclass uses the response probability helper from page "Response Probability Implementation" to score each sampled token without requesting a full logit history.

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
    verbose=True
)
```

Keep your existing model paths, chat handler and inference configuration where appropriate.

### 4. Save the prefix during the first generation

To try a single capture and restore, run this cell and the two cells in step 5. For the full pipeline, continue to the integration section, which handles capture and restore automatically.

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

### 5. Restore the prefix and generate another response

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

Notice that you are now calling `create_completion()` rather than `create_chat_completion()`.

Calling `create_chat_completion()` again would invoke the multimodal chat handler, which resets the context and evaluates the image and text input again.

By calling `create_completion()` directly with the restored prefix and the original completion arguments, you bypass this redundant input processing.

### 6. Recover the next-token probability distribution

Restoring the saved inference state recovers the model memory associated with the shared multimodal input.

However, the model also needs valid output logits to sample the first token of the next reasoning chain.

In the version of `llama-cpp-python` used in this Learning Path, loading a saved state marks the output logits as requiring re-evaluation.

The library automatically handles this during generation:

1. Identify the matching cached input prefix.
2. Remove the final prompt token from the cached sequence.
3. Re-evaluate that token at its original position.
4. Recover the next-token logits and resume autoregressive generation.

This allows the model to recover the required probability distribution by re-evaluating only the final prompt token rather than the entire multimodal input.

With verbose logging enabled, you should observe a message similar to:

```output
Llama.generate: 1087 prefix-match hit, remaining 1 prompt tokens to eval
```

The number of cached positions depends on your input.

The important part is that only one prompt token remains to be evaluated.

## Integrate KV cache reuse into self-consistency

You have now implemented the functionality required to save and restore the shared multimodal input prefix.

In the previous self-consistency implementation, each generation attempt called `create_chat_completion()`, resulting in repeated multimodal input processing.

You can now modify the generation callback so that only the first attempt calls `create_chat_completion()`. Subsequent attempts restore the saved prefix and call `create_completion()` directly.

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
            raise RuntimeError("No saved prefix state")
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
        messages
    )

    print("\nAnswer scores:", answer_scores)
    print("Selected attempt:", selected["attempt"])
    print("\nSelected completion:\n", selected["text"])
    print("\nFinal answer:", selected["answer"])

finally:
    llm.prefix_state = None
    llm.completion_args = None
    llm.capture_prefix = False
```

Once all generation attempts have completed, release the saved prefix snapshot by removing the references to it.

## Verify the implementation

Run the self-consistency cell with `verbose=True` on the model. The two cache messages refer to different stages:

- On attempt one, `Saved prefix: 1088 positions` means the notebook captured the evaluated prompt before sampling. The library can use the live logits at this point.
- On attempts two and three, look for `prefix-match hit, remaining 1 prompt tokens to eval` in the verbose output. For a snapshot of 1,088 positions, this reports a match of 1,087 positions and one prompt token replay to refresh the logits. The position count depends on the input.

The library writes the match message to standard error. After all three attempts finish, check the cell's verbose output and, if your notebook environment routes standard error there, the Jupyter server terminal. The save message confirms snapshot capture. The match message confirms the saved prefix was reused. If you see `partial kv removal not supported`, the library reports a fallback to full prompt evaluation.

You have now optimized the inference pipeline without changing the underlying reasoning algorithm.


## What you've accomplished and what's next

You can now save the evaluated image-and-text prefix before the first completion and restore it for later attempts while giving each attempt a different sampling seed. Check the verbose log for a prefix match and a single prompt token left to evaluate. In the next section, you'll time the first sampled token with reuse enabled and disabled.
