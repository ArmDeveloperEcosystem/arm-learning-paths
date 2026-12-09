---
title: Understand the Mali G2-Ultra NX workflow
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## What is a Mali G2-Ultra NX?

[Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) is a Mali GPU with dedicated neural accelerators (NX). These accelerators share the GPU’s memory system, caches, and control structures with the shader cores. Keeping neural processing close to graphics data helps reduce data movement when integrating models into a rendering pipeline.

![The neural accelerator and execution engine share memory and control structures within a Mali G2-Ultra NX shader core.#center](mali-g2-ultra-nx-architecture.png "Mali G2-Ultra NX integrates neural acceleration alongside shader execution")

To use these capabilities, you need both a prepared graph and an application that submits it through the ML Extensions for Vulkan. Understanding that boundary helps you identify whether a problem comes from model conversion, tensor bindings, or runtime execution.

## What will you build?

You will build an Android C++ command-line application that multiplies two small matrices on a phone with Mali G2-Ultra NX. You will prepare the graph on your host, deploy it with the application, and compare the phone’s result with a known INT32 reference.

Starting with one matrix multiplication (MatMul) makes the entire path inspectable before you attempt a larger neural graphics model. You can follow each input’s shape, element type, and binding from the graph definition to the output file. This is a functional validation exercise; the tiny workload does not demonstrate a performance improvement.

The application uses these building blocks:

| Building block | Role in this example |
| --- | --- |
| Tensor Operator Set Architecture (TOSA) | Describes the MatMul operation and tensor types in a framework-independent graph. |
| Model Converter | Converts the host-side TOSA graph into a deployable asset. |
| Vulkan Graph Format (VGF) | Packages the SPIR-V graph and metadata, including tensor shapes and bindings, in `matmul.vgf`. |
| NumPy | Creates the two input tensor files and checks the downloaded output. |
| Scenario Runner C++ library | Sets up Vulkan, loads the VGF, creates tensors, and submits the graph. |
| ML Extensions for Vulkan and the phone’s driver | Provide the runtime interface for executing the graph on the target device. |

## Follow the workflow

1. Check the host tools and the phone’s Vulkan support.
2. Define the INT8 MatMul graph in textual TOSA and convert it to VGF.
3. Generate two NumPy files containing the input matrices.
4. Cross-compile the C++ application for Android with the Android NDK.
5. Run the application on the phone and verify the INT32 output on your host.

For larger models, a framework exporter produces the graph instead of writing TOSA by hand. [Prepare models for neural graphics with Arm neural technology](/learning-paths/mobile-graphics-and-gaming/preparing-models-for-nt/) explains that model-preparation path. Here, you focus on the smaller graph-to-device execution path.

## What you've learned and what's next

You now know how Mali G2-Ultra NX connects neural acceleration to the GPU, and how the graph asset, input data, and C++ runtime fit together. Next, check your developer environment before creating the graph.
