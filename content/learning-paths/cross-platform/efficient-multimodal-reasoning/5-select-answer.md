---
title: Select an answer with weighted self-consistency
weight: 6
description: Generate candidate responses, group matching final answers, and select the answer with the largest combined weight.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Configure independent sampling

Self-consistency needs several candidates that start from the same input but can follow different reasoning paths. Use a nonzero temperature and a different random seed for each attempt:

```python
SAMPLING_TEMPERATURE = 0.5
BASE_SEED = 42
SELF_CONSISTENCY_SAMPLES = 3
```

The same temperature keeps the sampling configuration consistent. Incrementing the seed gives each attempt a different sequence of random choices. Different seeds don't guarantee different text, and candidates can still reach the same answer.

## Extract and normalize final answers

The system prompt requires a `Final Answer:` line. Extract that line and stop with a useful error if a response breaks the contract:

```python
import re


def extract_final_answer(response: str) -> str:
    """Extract the last Final Answer line from a response."""
    matches = re.findall(
        r"^\s*Final\s+Answer\s*:\s*(.+?)\s*$",
        response,
        flags=re.IGNORECASE | re.MULTILINE,
    )

    if not matches:
        raise ValueError(
            "The response is missing the required Final Answer line."
        )

    return matches[-1].strip()


def normalize_answer(answer: str) -> str:
    """Remove superficial differences before comparing answers."""
    normalized = answer.strip().lower()
    normalized = re.sub(r"[.!?]+$", "", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized
```

Check that capitalization, spacing, and trailing punctuation don't split equivalent answers into different groups:

```python
responses = [
    "Reasoning text.\nFinal Answer: CO2 Extinguisher.",
    "Different reasoning text.\nFinal Answer: CO2 extinguisher",
    "Another explanation.\nFinal Answer: CO2   EXTINGUISHER",
]

normalized_answers = [
    normalize_answer(extract_final_answer(response))
    for response in responses
]

assert normalized_answers == ["co2 extinguisher"] * 3
print("Answer extraction checks passed.")
```

The expected output is:

```output
Answer extraction checks passed.
```

## Build and combine weighted candidates

Represent each response as a candidate that contains its text, extracted answer, token scores, and response weight:

```python
def make_candidate(text, token_log_probs, attempt):
    """Create one weighted candidate from a generated response."""
    if not token_log_probs:
        raise ValueError("No generated-token log probabilities were collected.")

    answer = extract_final_answer(text)
    return {
        "attempt": attempt,
        "text": text,
        "answer": answer,
        "normalized_answer": normalize_answer(answer),
        "token_log_probs": list(token_log_probs),
        "mean_log_prob": float(np.mean(token_log_probs)),
        "weight": calculate_response_weight(token_log_probs),
    }


def aggregate_responses(candidates):
    """Sum weights by answer and select one supporting completion."""
    answer_scores = {}
    for candidate in candidates:
        answer = candidate["normalized_answer"]
        answer_scores[answer] = (
            answer_scores.get(answer, 0.0) + candidate["weight"]
        )

    winning_answer = max(answer_scores, key=answer_scores.get)
    selected = max(
        (
            candidate
            for candidate in candidates
            if candidate["normalized_answer"] == winning_answer
        ),
        key=lambda candidate: candidate["mean_log_prob"],
    )
    return selected, answer_scores
```

If several candidates produce `CO2 extinguisher`, their weights contribute to the same answer score. The selected completion is the highest-weight candidate that supports the winning answer.

## Collect token scores during generation

The following callback reads the model logits before each token is sampled. It records the log probability of the token chosen by llama-cpp-python without storing the full logit history:

```python
def generate_response(messages, attempt):
    """Generate one response and collect its sampled-token scores."""
    token_log_probs = []
    original_sample = llm.sample

    def sample_and_score(*args, **kwargs):
        logits = np.ctypeslib.as_array(
            llama_cpp.llama_get_logits_ith(llm.ctx, -1),
            shape=(llm.n_vocab(),),
        ).copy()
        token_id = original_sample(*args, **kwargs)
        token_log_probs.append(
            calculate_log_probability(logits, token_id)
        )
        return token_id

    llm.reset()
    llm.sample = sample_and_score
    try:
        completion = llm.create_chat_completion(
            messages=messages,
            temperature=SAMPLING_TEMPERATURE,
            seed=BASE_SEED + attempt - 1,
            max_tokens=512,
            stream=False,
        )
    finally:
        llm.sample = original_sample

    text = completion["choices"][0]["message"]["content"]
    return text, token_log_probs
```

## Generate and select the final answer

Run three attempts, turn them into weighted candidates, and combine matching answers:

```python
def run_self_consistency(
    generate,
    messages,
    samples=SELF_CONSISTENCY_SAMPLES,
):
    """Generate candidates and aggregate their answer weights."""
    candidates = []

    for attempt in range(1, samples + 1):
        text, token_log_probs = generate(messages, attempt)
        candidate = make_candidate(text, token_log_probs, attempt)
        candidates.append(candidate)

        print(f"Attempt {attempt}/{samples}: {candidate['answer']}")
        print(
            f"  mean log probability = {candidate['mean_log_prob']:.4f}, "
            f"weight = {candidate['weight']:.4f}"
        )

    selected, answer_scores = aggregate_responses(candidates)
    return selected, answer_scores, candidates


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
```

The weights and wording vary, but the output should show three extracted answers, a grouped score for the CO2 answer, and this final confirmation:

```output
Validation passed: the selected answer identifies CO2.
```

## What you've accomplished and what's next

You generated three candidates, rejected responses without a parseable final answer, combined the weights of matching answers, and checked the result against a known correct answer. Next, you'll avoid processing the same image and prompt from the beginning for every candidate.
