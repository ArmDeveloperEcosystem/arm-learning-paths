---
title: Understand the Mali G2-Ultra NX workflow
description: Trace the TOSA-to-Vulkan workflow for an Android MatMul application and identify how its graph, tensors, and Scenario Runner fit together.
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## What Mali G2-Ultra NX is

[Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) is a Mali GPU with dedicated neural accelerators (NX). These accelerators share the memory system, caches, and control structures of the GPU with the shader cores. Keeping neural processing close to graphics data reduces data movement when integrating models into a rendering pipeline.

![The neural accelerator and execution engine share memory and control structures within a Mali G2-Ultra NX shader core.#center](mali-g2-ultra-nx-architecture.png "Mali G2-Ultra NX integrates neural acceleration alongside shader execution")

To use these capabilities, you need both a prepared graph and an application that submits it through the ML Extensions for Vulkan. Understanding that boundary helps you identify whether a problem comes from model conversion, tensor bindings, or runtime execution.

## What you'll build to run a graph on NX

You'll build an Android C++ command-line application that multiplies two small matrices. You'll run it on a phone with Mali G2-Ultra NX. You'll prepare the graph on your host, deploy it with the application, and compare the phone result with a known INT32 reference.

Starting with one matrix multiplication (MatMul) makes the entire path inspectable before you attempt a larger neural graphics model. You can follow the shape, element type, and binding of each input from the graph definition to the output file.

The application uses the following components:

| Component | Role in this example |
| --- | --- |
| Tensor Operator Set Architecture (TOSA) | Describes the MatMul operation and tensor types in a framework-independent graph. |
| Model Converter | Converts the host-side TOSA graph into a deployable asset. |
| Vulkan Graph Format (VGF) | Packages the SPIR-V graph and metadata, including tensor shapes and bindings, in `matmul.vgf`. |
| NumPy | Creates the two input tensor files and checks the downloaded output. |
| Scenario Runner C++ library | Sets up Vulkan, loads the VGF, creates tensors, and submits the graph. |
| ML Extensions for Vulkan and the phone driver | Provide the runtime interface for running the graph on the target device. |

You'll perform the following steps:

1. Check the host tools and whether your phone supports Vulkan extensions.
2. Define the INT8 MatMul graph in textual TOSA and convert it to VGF.
3. Generate two NumPy files containing the input matrices.
4. Cross-compile the C++ application for Android with the Android NDK.
5. Run the application on the phone and verify the INT32 output on your host.

For larger models, a framework exporter produces the graph instead of writing TOSA by hand. For more information about that model preparation path, see [Prepare models for neural graphics with Arm neural technology](/learning-paths/mobile-graphics-and-gaming/preparing-models-for-nt/). In this Learning Path, you'll focus on the smaller graph-to-device path.

## What you've learned and what's next

You now know how Mali G2-Ultra NX connects neural acceleration to the GPU. You also learned how the graph asset, input data, and C++ runtime fit together.

Next, you'll check your developer environment before creating the graph.
