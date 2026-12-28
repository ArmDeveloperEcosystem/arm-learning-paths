---
title: Run baseline multimodal inference
weight: 4
description: Load Gemma 4 with llama-cpp-python and generate a structured answer from an image and question.

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Load the model and vision projector

Import the classes and libraries used by the remaining notebook cells:

```python
from typing import Optional
import base64
import mimetypes

import llama_cpp
import numpy as np
from llama_cpp import Llama
from llama_cpp.llama_chat_format import Gemma4ChatHandler
```

Gemma 4 uses a separate vision projector to turn the image into representations that the language model can process. Create the projector handler, then load the language model:

```python
chat_handler = Gemma4ChatHandler(
    clip_model_path="mmproj-F16.gguf",
    verbose=True,
)

llm = Llama(
    model_path="gemma-4-E2B-it-Q4_0.gguf",
    chat_handler=chat_handler,
    chat_format="gemma",
    n_batch=128,
    n_ctx=4096,
    n_threads=8,
)
```

The chat handler formats the conversation for Gemma 4 and processes the image before text generation begins.

## Convert the image to a data URL

The chat handler accepts the image as a data URL. Add this helper to read the local image, detect its media type, and encode its bytes:

```python
def image_path_to_data_url(image_path: str) -> str:
    """Encode a local image as a data URL."""
    mime_type, _ = mimetypes.guess_type(image_path)
    mime_type = mime_type or "image/png"

    with open(image_path, "rb") as image_file:
        encoded = base64.b64encode(image_file.read()).decode("utf-8")

    return f"data:{mime_type};base64,{encoded}"
```

## Define a consistent answer format

Weighted self-consistency can combine responses only when it can extract the final answer from each one. Require every response to end with the same marker:

```python
system_prompt = """
You are a visual step-by-step instructor.

Determine:
GOAL: what the user is trying to achieve.
NOW: the physical state visible in the latest image.
NEXT: the single immediate physical change needed to move NOW toward GOAL.

The latest image overrides earlier visual states. Do not repeat completed steps.

VALIDATION OVERRIDES NEXT-STEP INSTRUCTIONS:
When the user asks whether an object, interpretation, or action is correct:
1. Decide whether it is correct.
2. If correct, confirm it, then optionally give the next step.
3. If incorrect, identify the mistake and stop.
Never interpret the question itself as confirmation.

If the user shows or describes an attempted action, verify it against the previous instruction and latest image before continuing. If it is wrong, correct the specific mistake first.

If you can visually identify the part needed for NEXT, give one instruction specifying the visible part, where it is, and how to manipulate it.

Do not merely say to remove, open, replace, connect, or adjust something. Do not rely on generic knowledge about how similar objects usually work.

Never tell the user to "look for," "check for," or "try" a possible mechanism. If you cannot identify the actionable part in the current image, ask for one specific view that would reveal it.

When the user asks a direct factual question about the image, answer it directly instead of giving a physical next step.

Do not guess. Keep the response to 1–2 short sentences. When a next step is required, give only that next step.
End every response with exactly one line in this format:
Final Answer: <short answer>
"""

user_prompt = (
    "Which extinguisher shown is suitable for electrical fires? "
    "Answer with the extinguisher type."
)
image_path = "extinguisher-1.jpg"

messages = [
    {
        "role": "system",
        "content": system_prompt,
    },
    {
        "role": "user",
        "content": [
            {
                "type": "image_url",
                "image_url": {
                    "url": image_path_to_data_url(image_path),
                },
            },
            {
                "type": "text",
                "text": user_prompt,
            },
        ],
    },
]
```

## Generate the baseline response

Create a small wrapper around `create_chat_completion()` and run one deterministic response with a temperature of `0.0`:

```python
def run(messages: list, temperature: float, max_tokens: int) -> str:
    response = llm.create_chat_completion(
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response["choices"][0]["message"]["content"]


baseline_response = run(messages, temperature=0.0, max_tokens=512)
print(baseline_response)

assert "Final Answer:" in baseline_response, (
    "The response is missing the required Final Answer line."
)
```

The output is similar to:

```output
The CO2 extinguisher is suitable because it does not use a conductive water stream.
Final Answer: CO2 extinguisher
```

The wording can vary, but the final line must use the required marker. That marker allows the later code to compare candidate answers without treating their explanations as different answers.

## What you've accomplished and what's next

You loaded the model and vision projector, sent one image-and-text message, and enforced a machine-readable final-answer format. Next, you'll calculate a confidence weight for each sampled response.
