---
title: Sample Multimodal Model Inference
weight: 3
description: Implementation of multimodal LLM inference in llama-cpp-python

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Import the required libraries and initializing the model objects
Import the required classes and libraries to your workspace:
```python
from typing import Optional
import numpy as np
from llama_cpp import Llama
from llama_cpp.llama_chat_format import Gemma4ChatHandler
import llama_cpp
```

Set up the Llama object
```python
chat_handler = Gemma4ChatHandler(clip_model_path="mmproj-F16.gguf", verbose=True) # a separate multimodal projector file is required for Gemma 4 E2B LLM to process the image input
# Load the language model with the multimodal chat handler.
llm = Llama(
    "gemma-4-E2B-it-Q4_0.gguf",
    chat_handler=chat_handler,
    chat_format="gemma",
    n_batch=128,
    n_ctx=4096,
    n_threads = 8
)
```
Chat Handlers format prompts and responses according to the conversation style required by the different models. 

## Main multimodal inference in llama-cpp-python

Image encoding is required for image input to llm object:
```python
import mimetypes
import base64

def image_path_to_data_url(image_path: str):
    """
    Converts image file to data url by encoding image in base64
    """
    mime_type, _ = mimetypes.guess_type(image_path)
    mime_type = mime_type or "image/png"

    with open(image_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")

    # Package the image bytes as a URL the chat handler can read.
    return f"data:{mime_type};base64,{encoded}"
```
The main llama-cpp-python function for LLM or MLLM inference is the  create_chat_completion(...) function. It is a high-level API from Llama class of llama-cpp-python library. Chat completion requires that the model knows how to format the messages into a single prompt. It automatically formats the input to the message format that is compatible with the model’s expected chat template. For multimodal inference, a compatible chat handler also processes the multimodal input and evaluates the multimodal prompt before initiating the autoregressive generation. This abstracts the underlying inference pipeline, allowing developers to generate responses without manually implementing input encoding, prompt prefill, token sampling or autoregressive decoding. 

Under the hood, the multimodal projector projects the multimodal input representations into the language model space. The language model then processes the text embeddings from the user's query alongside the multimodal representation to generate the response token, one at a time. 

The main inference pipeline:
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

Never tell the user to “look for,” “check for,” or “try” a possible mechanism. If you cannot identify the actionable part in the current image, ask for one specific view that would reveal it.

Do not guess. Give only the next step in 1–2 short sentences.""" # Feel free to experiment with the system prompts here

user_prompt = "Which one is suitable for electrical fires?" # A placeholder user question. Could be empty.

image_path = "extinguisher-1.jpg" # A placeholder user image input

# Send the image and question together in one user message.
messages=[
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

def run(messages:list, temperature: Optional[float], max_tokens:Optional[int]):
    response = llm.create_chat_completion(
        messages = messages,
        temperature = temperature,
        max_tokens = max_tokens
    )
    # Read the assistant’s reply from the first completion choice.
    return response["choices"][0]["message"]["content"]

print(run(messages, 0.0, 512))
```


## What you've accomplished and what's next

You can now use `run()` to send an image and a text question to Gemma 4 and read the generated reply in your notebook. Change the question or the input image to test another query. In the next section, you'll see how sampling several replies to the same query gives you multiple answers to compare.
