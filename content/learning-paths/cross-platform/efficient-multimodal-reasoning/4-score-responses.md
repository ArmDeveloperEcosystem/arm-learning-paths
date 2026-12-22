---
title: Score candidate responses
weight: 5
description: Convert generated-token probabilities into a length-normalized confidence weight for each candidate response.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Turn token scores into one response weight

The model assigns a score, called a *logit*, to every possible next token. A softmax calculation converts those logits into probabilities. The generated token's log probability is:

\[
\log p_i = z_i - \log\left(\sum_{j=1}^{V}e^{z_j}\right)
\]

In this equation, \(z_i\) is the selected token's logit and \(V\) is the model vocabulary size.

A complete response contains many generated tokens. Multiplying all token probabilities would produce an extremely small number, and longer responses would tend to receive lower scores. Instead, calculate the mean log probability across the response:

\[
\bar{\ell}=\frac{1}{N}\sum_{i=1}^{N}\log p_i
\]

Here, \(N\) is the number of generated tokens. Taking the mean makes responses of different lengths easier to compare.

Convert the mean back to a positive weight:

\[
w=\exp(\bar{\ell})
\]

The result is the geometric mean of the generated-token probabilities. A larger value means the model assigned higher probabilities to the response's tokens on average. It doesn't prove that the answer is correct.

## Implement the calculations

Add two helper functions to the notebook. Shifting the logits by their maximum value keeps the exponential calculation numerically stable:

```python
def calculate_log_probability(logits: np.ndarray, token_id: int) -> float:
    """Return the selected token's log probability."""
    logits = np.asarray(logits, dtype=np.float64)
    max_logit = np.max(logits)
    log_sum_exp = max_logit + np.log(
        np.sum(np.exp(logits - max_logit))
    )
    return float(logits[token_id] - log_sum_exp)


def calculate_response_weight(token_log_probs: list[float]) -> float:
    """Return the geometric mean of the collected token probabilities."""
    if not token_log_probs:
        raise ValueError("No generated-token log probabilities were collected.")

    mean_log_prob = np.mean(token_log_probs)
    return float(np.exp(mean_log_prob))
```

## Check the calculation

If three tokens have equal logits, each token must have a probability of one third. Run this small check before using live model output:

```python
logits = np.array([0.0, 0.0, 0.0])
log_probability = calculate_log_probability(logits, token_id=0)

assert np.isclose(log_probability, np.log(1 / 3))
assert np.isclose(
    calculate_response_weight([log_probability]),
    1 / 3,
)

print("Response scoring checks passed.")
```

The expected output is:

```output
Response scoring checks passed.
```

## What you've accomplished and what's next

You can now convert one sampled token's logits into a log probability and combine a response's token probabilities into one length-normalized weight. Next, you'll extract comparable final answers and use those weights to select a result.
