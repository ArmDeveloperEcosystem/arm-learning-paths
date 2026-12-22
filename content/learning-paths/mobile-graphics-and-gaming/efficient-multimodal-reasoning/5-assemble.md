---
title: Combining Self-Consistency with Response Probability
weight: 6
description: Putting all that you have learned so far together into a pipeline.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Important Configurations to Preserve Independent Sampling
```python
SAMPLING_TEMPERATURE = 0.5 # required to be non-zero to encourage diverse reasoning chains
BASE_SEED = 42
SELF_CONSISTENCY_SAMPLES = 3
```

Although all reasoning chains process the same multimodal input, they should explore different reasoning paths. To achieve this, maintain a non-zero sampling temperature and initialize each generation attempt with a different random seed. In this implementation, use a sampling temperature of `0.5` across all generation attempts, while incrementing the random seed for each attempt. This allows the model to sample different reasoning chains from the same initial probability distribution from the same multimodal input.

Note that independent sampling does not guarantee different responses, as multiple reasoning chains may still arrive at the same answer.

## Answer extraction and normalization

Before selecting a final answer from the three generated candidate responses, you need to extract and normalize their individual final answers. Although independent reasoning chains may follow different reasoning paths, they can arrive at the same final answer. These answers may also contain superficial formatting differences, such as capitalization, punctuation or whitespace. Normalization allows you to group matching answers together so that their votes are not treated separately due to these formatting differences.

In conventional self-consistency, the most frequently occurring answer is selected through majority voting. In response-probability-weighted self-consistency, you instead aggregate the likelihood weights of reasoning chains that share the same normalized final answer. This ensures that each reasoning chain contributes its weight to the appropriate answer group during final answer selection.

Copy and paste the following helper functions for answer extraction and normalization:
```python
import re


def extract_final_answer(response: str) -> str:
    # First, look for the JSON-style final answer.
    match = re.search(
        r'"final_answer"\s*:\s*"([^"]*)"',
        response,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    # Otherwise, find the last "Final Answer:" line.
    matches = re.findall(
        r"^\s*Final\s+Answer\s*:\s*(.+?)\s*$",
        response,
        flags=re.IGNORECASE | re.MULTILINE
    )

    if matches:
        return matches[-1].strip()

    # Fall back to the entire response.
    return response.strip()


def normalize_answer(answer: str) -> str:
    normalized = answer.strip().lower()

    # Remove one trailing full stop.
    normalized = normalized.removesuffix(".")

    # Replace consecutive whitespace with one space.
    normalized = re.sub(r"\s+", " ", normalized)

    return normalized
```
which will do the following:
```python
responses = [
    """
    The image shows several fire extinguishers.
    Final Answer: CO2 Extinguisher.
    """,
    """
    {"reasoning": "CO2 is suitable for electrical fires",
     "final_answer": "CO2 extinguisher"}
    """,
    """
    After examining the image:
    Final Answer: CO2   EXTINGUISHER
    """
]

for response in responses:
    answer = extract_final_answer(response)
    normalized = normalize_answer(answer)

    print(f"Extracted answer: {answer}")
    print(f"Normalised answer: {normalized}")
    print()
```
the output should be:
```output
Extracted answer: CO2 Extinguisher.
Normalised answer: co2 extinguisher

Extracted answer: CO2 extinguisher
Normalised answer: co2 extinguisher

Extracted answer: CO2   EXTINGUISHER
Normalised answer: co2 extinguisher
```


## Run independent attempts
```python
def run_self_consistency(generate, messages, samples=SELF_CONSISTENCY_SAMPLES):
    """Generate independent completions and aggregate their answer weights."""
    candidates = []
    for attempt in range(1, samples + 1):
        text, token_log_probs = generate(messages, attempt)
        # Turn this completion into one weighted vote.
        candidate = make_candidate(text, token_log_probs, attempt)
        candidates.append(candidate)
        print(f"Attempt {attempt}/{samples}: {candidate['answer']}")
        print(f"  mean log probability = {candidate['mean_log_prob']:.4f}, "
              f"weight = {candidate['weight']:.4f}")

    selected, answer_scores = aggregated_response(candidates)
    return selected, answer_scores, candidates
```

```python
def generate_response(messages, attempt):
    """Collect actual sampled-token probabilities without storing all logits."""
    token_log_probs = []
    original_sample = llm.sample

    def sample_and_score(*args, **kwargs):
        # Copy the current raw model logits before sampling modifies them.
        logits = np.ctypeslib.as_array(
            llama_cpp.llama_get_logits_ith(llm.ctx, -1),
            shape=(llm.n_vocab(),)
        ).copy()
        # Score the token the original sampler actually chose.
        token_id = original_sample(*args, **kwargs)
        token_log_probs.append(calculateLogProbability(logits, token_id))
        return token_id

    # Reset between attempts; resend the complete image, text and system prompt.
    llm.reset()
    # Install the scoring hook for this attempt only.
    llm.sample = sample_and_score
    try:
        completion = llm.create_chat_completion(
            messages=messages,
            temperature=SAMPLING_TEMPERATURE,
            # Give each attempt its own random seed.
            seed=BASE_SEED + attempt -1,
            max_tokens=512
        )
    finally:
        # Leave the existing Llama instance usable after this call.
        llm.sample = original_sample

    text = completion["choices"][0]["message"]["content"]
    return text, token_log_probs
```

## Generate and select the final response
```python
selected, answer_scores, candidates = run_self_consistency(generate_response, messages)
print("\nAnswer scores:", answer_scores)
print("Selected attempt:", selected["attempt"])
print("\nSelected completion:\n", selected["text"])
print("\nFinal answer:", selected["answer"])
```


## What you've accomplished and what's next

You can now run three seeded attempts on the same image and question, inspect each attempt's answer and weight, and see which normalized answer has the highest combined score. The notebook also displays the highest-weight completion for that answer. In the next section, you'll reuse the evaluated input across attempts to avoid repeated image encoding and text prefill.
