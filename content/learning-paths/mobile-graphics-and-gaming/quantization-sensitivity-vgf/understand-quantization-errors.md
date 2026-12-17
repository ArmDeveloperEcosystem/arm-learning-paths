---
title: Understand where quantization affects your model
description: Learn how to distinguish local quantization error at a layer from its effect on a model's final prediction.
weight: 2
layout: "learningpathall"
---

## Why quantized models lose accuracy

Quantizing a model from 32-bit floating point (FP32) to 8-bit integers (INT8) reduces memory and compute cost on Arm Mali GPUs. Many layers handle this reduced precision with little impact. Others are more sensitive. Their rounding and clipping errors propagate through the network, causing a classifier to misclassify images it used to recognize.

When accuracy drops, excluding layers by trial and error is slow and reveals little. Even when you find a layer whose output differs substantially from the FP32 reference, keeping it in floating point might not restore accuracy.

That layer might be carrying error forward from an earlier operation, while a smaller error upstream drives the final misclassification. To find the right layers, first locate where numerical errors appear in the graph. Then measure how keeping each candidate layer in FP32 changes the final output.

You can use a systematic workflow to make better quantization choices instead of guessing. One way is by comparing an FP32 model with its INT8 counterpart to see where errors appear and which layers matter most.

## Compare two versions of a model

You'll start with a small PyTorch model that has two linear layers. The original model uses FP32, and the Arm Vulkan Graph Format (VGF) quantizer maps a range of values to INT8. Rounding to the nearest available value introduces error.

You'll use Google Model Explorer to find where the two models disagree. Then you'll keep one layer at a time in FP32 and measure how much closer the output gets to the reference. A model that uses both precisions is a mixed-precision model.

![Workflow from an FP32 reference through INT8 quantization, error inspection, and individual layer tests to validation on held-out data.#center](images/workflow.webp "How to choose and validate a mixed-precision configuration")

The example generates its own inputs. You can complete the exercise without an image dataset or an Arm GPU. You'll compare exported PyTorch graphs before ExecuTorch converts them for the target device.

## What you've learned and what's next

Comparing each layer's quantized output with the FP32 reference helps you pick candidate layers to investigate. To decide whether to keep a layer in FP32, you need to measure how that change affects the model's final output.

Next, you'll set up ExecuTorch and Model Explorer.
