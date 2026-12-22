---
title: Response Probability Implementation
weight: 5
description: Explanation on theory of response probability for final answer selection and how to implement it

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## How do we score an individual response?

Before implementing response-probability-weighted self-consistency, you need a way to quantify the likelihood of an individual model response.

You can achieve this by calculating the log probability of each generated token, averaging these values across the response, and converting the result into a response likelihood weight.

### 1. Token log probability

During autoregressive generation, the model produces a set of logits representing the unnormalized scores of all tokens in its vocabulary. Applying the softmax function converts these logits into a probability distribution.

The log probability of the selected token is calculated as:

\[
\log p_i = z_i - \log\left(\sum_{j=1}^{V}e^{z_j}\right)
\]

Where:

- \(p_i\) is the probability of the selected token at generation step \(i\).
- \(z_i\) is the logit of the selected token.
- \(z_j\) is the logit of vocabulary token \(j\) at the same generation step.
- \(V\) is the vocabulary size.

Using log probabilities avoids the numerical underflow associated with multiplying many small token probabilities together.

### 2. Mean response log probability

A generated response consists of multiple tokens, including those forming the reasoning chain and the final answer.

Since responses can vary in length, directly comparing their cumulative log probabilities can favor shorter responses. To account for this, calculate the mean log probability across all collected tokens:

\[
\bar{\ell}=\frac{1}{N}\sum_{i=1}^{N}\log p_i
\]

Where:

- \(N\) is the number of collected tokens in the response.
- \(\log p_i\) is the log probability of the token generated at step \(i\).
- \(\bar{\ell}\) is the mean response log probability.

This provides a length-normalized likelihood score, allowing responses of different lengths to be compared.

### 3. Response probability weight

To convert the mean log probability into a positive likelihood weight, apply the exponential function:

\[
w=\exp(\bar{\ell})
\]

This weight is equivalent to the geometric mean of the selected token probabilities. A higher weight indicates that the model, on average, assigned higher probabilities to the tokens in the generated response.

In the next section on self-consistency, you will use these weights to aggregate multiple reasoning chains and select the final answer.

Note that this weight represents the model's likelihood of its generated tokens, not a calibrated probability that the response is correct.

## Implement response probability

Now that you understand how response likelihood is calculated, you can integrate these calculations into the existing llama-cpp-python inference pipeline.

### 1. Calculate the log probability of a generated token
```python
def calculateLogProbability(logits:np.ndarray, token_id:int):

    logits = np.asarray(logits, dtype=np.float64)

    # Shift the logits before exponentiating to avoid overflow.
    max_logit = np.max(logits)

    log_sum_exp = max_logit + np.log(
        np.sum(np.exp(logits - max_logit))
    )

    # Subtract the log normalizer to get the sampled token’s log probability.
    return float(logits[token_id] - log_sum_exp)


def calculateResponseWeight(token_log_probs):

    # Normalize by the number of scored tokens before converting to a weight.
    mean_log_prob = np.mean(token_log_probs)

    return float(np.exp(mean_log_prob))
```

You may test and validate that your implementation is logically correct by running the following:
```python
# Unit test for logical correctness
logits = np.array([0.0, 0.0, 0.0])

log_prob = calculateLogProbability(logits, 0)

assert np.isclose(log_prob, np.log(1 / 3))

print("Token log probability test passed.")
```
The expected successful output should be "Token log probability test passed." with no `AssertionError`.

### 2. Aggregate the same final answers

Get the total score for the chains that results in same final answer

```python
def aggregated_response(candidates):
    """Sum response weights for each answer and choose its best completion."""
    answer_scores = {}
    for candidate in candidates:
        # Group completions by normalized answer so their weights can be summed.
        answer = candidate["normalized_answer"]
        answer_scores[answer] = answer_scores.get(answer, 0.0) + candidate["weight"]

    winning_answer = max(answer_scores, key=answer_scores.get)
    # Keep the strongest completion among those that support the winning answer.
    selected = max(
        (candidate for candidate in candidates
         if candidate["normalized_answer"] == winning_answer),
        key=lambda candidate: candidate["mean_log_prob"]
    )
    return selected, answer_scores
```

### 3. Score all sampled output tokens in each chain 
```python
def make_candidate(text, token_log_probs, attempt):
    """Score all sampled output tokens, including reasoning and the end token."""
    assert len(token_log_probs) > 0, "No generated-token log probabilities were collected"
    answer = extract_final_answer(text)
    return {
        "attempt": attempt,
        "text": text,
        "answer": answer,
        "normalized_answer": normalize_answer(answer),
        "token_log_probs": list(token_log_probs),
        "mean_log_prob": float(np.mean(token_log_probs)),
        "weight": calculateResponseWeight(token_log_probs),
    }
```

## What you've accomplished and what's next

You can now turn a sampled token's logits into a log probability and combine a response's token log probabilities into one length-normalized weight. Use the three-equal-logits check to verify that each token gets a probability of one third. In the next section, you'll collect scores during live generation and use them to rank answers.
