---
title: Understand and estimate Mali G2-Ultra NX throughput
description: Learn how Mali G2-Ultra NX accelerates neural workloads and calculate an illustrative dense INT8 peak for an example configuration.
weight: 2
draft: true
layout: learningpathall
---

## What Mali G2-Ultra NX is

[Arm Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) is a Mali GPU with dedicated neural accelerators. The accelerators are integrated with the shader cores and reuse the GPU memory system, coherent caches, and control structures. This makes it possible to run neural workloads close to graphics data without moving tensors to a separate processor.

You'll build an Android C++ benchmark that submits one dense INT8 convolution through the ML Extensions for Vulkan. You'll then validate every output element and calculate the benchmark's effective throughput. The benchmark answers a narrow question: how quickly can this device run a compute-dense Conv2D graph? It does not measure complete application latency, image quality, power, or frame time.

The workflow uses the following components:

| Component | Role in the benchmark |
| --- | --- |
| TOSA and Model Converter | Define the Conv2D graph and convert it into a deployable asset. |
| Vulkan Graph Format (VGF) | Package the graph, constants, tensor types, and bindings. |
| Scenario Runner | Create the Vulkan data graph pipeline and submit timed dispatches. |
| NumPy | Generate reproducible input data and verify the device output. |
| GPU timestamps | Measure the time spent executing batches of graph dispatches. |
| Perfetto | Optionally observe device-specific clock behavior while the benchmark runs. |

For a smaller introduction to these building blocks, see [Run an INT8 MatMul graph on Mali G2-Ultra NX](../../nx-101/).

## How do theoretical and measured throughput differ?

A theoretical peak is a ceiling calculated from architectural inputs. It depends on how many neural accelerators are present, how many multiply-accumulate operations (MACs) each can perform per accelerator clock, and how quickly that clock runs.

The benchmark reports *effective TOPS*: the number of mathematical Conv2D operations divided by measured GPU execution time. Effective TOPS is useful for comparing repeated runs of this graph, but it is not a count of executed hardware instructions.

## Inputs for the calculation

Each neural accelerator supports a maximum dense INT8 throughput of 1,024 MACs per accelerator clock. To demonstrate the peak calculation, use an example configuration with eight neural accelerators running at a 1 GHz reference clock. For another configuration, substitute its verified accelerator count and operating frequency.

| Input | Symbol | Value used |
| --- | --- | --- |
| Example number of neural accelerators | \(N\) | 8 |
| Maximum dense INT8 throughput per neural accelerator | \(M\) | 1,024 MACs per accelerator clock |
| Example neural accelerator clock frequency | \(f_{\mathrm{NX}}\) | 1 GHz (\(10^9\) cycles per second) |

## Calculate peak throughput

Count each MAC as two operations, one multiplication and one addition. Divide operations per second by \(10^{12}\) to get TOPS. Enter the NX frequency in hertz.

\[
\text{Peak TOPS} = \frac{N \times M \times f_{\mathrm{NX}} \times 2}{10^{12}}
\]

## Work through an eight-accelerator example

**One neural accelerator.** At 1 GHz, multiply the MACs per cycle by the cycles per second and convert to TOPS.

\[
\frac{1 \times 1{,}024 \times 10^9 \times 2}{10^{12}} = 2.048\ \mathrm{TOPS}
\]

**Eight neural accelerators.** With all eight accelerators operating at their full MAC rate, the theoretical peak at the 1 GHz reference clock is

\[
8 \times 2.048\ \mathrm{TOPS} = 16.384\ \mathrm{TOPS}
\]

The 16.384 TOPS figure is the ceiling for this worked configuration. A device-specific peak depends on the device's verified accelerator count and operating frequency.

## What you've learned and what's next

You now know what the benchmark measures, how its graph-to-device components fit together, and which assumptions produce the 16.384 TOPS reference value.

Next, you'll use a Roofline model to reason about the relationship between computation and data movement.
