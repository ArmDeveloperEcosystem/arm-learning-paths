---
title: Understand where quantization affects your model
description: Learn how to distinguish local quantization error at a layer from its effect on a model's final prediction.
weight: 2
layout: "learningpathall"
---

## Why quantization sensitivity matters

Quantizing a model from 32-bit floating point (FP32) to 8-bit integers (INT8) can reduce model storage, memory bandwidth, and compute cost on Mali GPUs with dedicated neural accelerators (NX), such as Arm Mali G2-Ultra NX. That benefit matters only if the deployed model still produces acceptable results. Many layers handle the reduced precision with little impact. Others are more sensitive. Their rounding and clipping errors can propagate through the network and cause a classifier to misclassify images it previously recognized.

When accuracy drops, keeping layers in FP32 by trial and error is slow and can give up INT8 benefits without fixing the model. Even when you find a layer whose output differs substantially from the FP32 reference, keeping it in floating point might not restore accuracy.

That layer might be carrying error forward from an earlier operation, while a smaller error upstream drives the final misclassification. To find the right layers, first locate where numerical errors appear in the graph. Then measure how keeping each candidate layer in FP32 changes the final output.

You can use a systematic workflow to decide whether mixed precision is worth the cost before you commit to a deployment configuration. Compare an FP32 model with its INT8 counterpart to see where errors appear, then run controlled experiments to learn which layers affect the final output.

To follow this advanced workflow, be comfortable reading Python, following data through PyTorch modules, and interpreting numerical model outputs.

## Understand where VGF fits

The VGF file format packages a compiled graph and its metadata for execution through the Vulkan stack. In an ExecuTorch deployment workflow, the Arm VGF backend lowers supported PyTorch operations through Tensor Operator Set Architecture (TOSA), converts them to `.vgf`, and packages the VGF data in an ExecuTorch program.

This Learning Path works one step earlier. The `VgfQuantizer` applies the quantization configuration used for the VGF `TOSA-1.0+INT` target, and the analysis tools compare the resulting PyTorch 2 Export (PT2E) graph with an FP32 reference. They let you investigate quantization choices without compiling a VGF binary or running a model on a GPU.

The host-side results help you choose candidates; they don't prove that a mixed-precision model will be faster or more accurate on a target device. After selecting a configuration, export it with the VGF backend and measure accuracy and latency on a Mali GPU with dedicated neural accelerators (NX), such as Arm Mali G2-Ultra NX.

## Compare two versions of a model

You'll start with a small PyTorch model that has two linear layers. The original model uses FP32, and the Arm VGF quantizer maps a range of values to INT8. Rounding to the nearest available value introduces error.

You'll use Google Model Explorer to find where the two models disagree. Then you'll keep one layer at a time in FP32 and measure how much closer the output gets to the reference. A model that uses both precisions is a mixed-precision model.

![Workflow from an FP32 reference through INT8 quantization, error inspection, and individual layer tests to validation on held-out data.#center](images/workflow.webp "How to choose and validate a mixed-precision configuration")

The example generates its own inputs. You can complete the core exercise without an image dataset or an Arm GPU. You'll compare exported PyTorch graphs before ExecuTorch lowers and packages the model for the target device.

## What you've learned and what's next

Comparing each layer's quantized output with the FP32 reference helps you pick candidate layers to investigate. To decide whether to keep a layer in FP32, you need to measure how that change affects the model's final output.

Next, you'll set up ExecuTorch and Model Explorer.
