---
title: Define the Conv2D benchmark
description: Define the dense INT8 Conv2D graph, calculate its operation count, and estimate its logical arithmetic intensity.
weight: 4
draft: true
layout: learningpathall
---

## Why use Conv2D?

A dense Conv2D provides several forms of reuse in one operation:

- The same filter weights contribute to every output position.
- Each input window contributes to many output channels.
- Adjacent sliding windows overlap when the stride is smaller than the filter.

A single Conv2D graph dispatch exposes enough independent output work to study how close NX can get to its arithmetic ceiling.

## Define the benchmark

| Tensor | Layout | Shape | Element type |
| --- | --- | --- | --- |
| Input | NHWC | `[1, 516, 20, 128]` | Signed INT8 |
| Filter | OHWI | `[256, 5, 5, 128]` | Signed INT8 |
| Output | NHWC | `[1, 512, 16, 256]` | INT32 |

Use stride and dilation of one, no padding, one group, and zero bias and zero points. The input and output layouts are batch, height, width, channels. The filter layout is output channels, filter height, filter width, input channels. Each dispatch computes one complete convolution.

```text
MACs per dispatch = 1 × 512 × 16 × 256 × 5 × 5 × 128
                  = 6,710,886,400

Operations per dispatch = 2 × 6,710,886,400
                        = 13,421,772,800
```

The 5×5 filter supplies substantial work per output element, and the 8,192 output positions reuse the same weights.

## Roofline analysis

The Roofline model bounds throughput by the lower of the arithmetic peak and the throughput that memory can supply. Express arithmetic intensity in operations per byte and use a bandwidth estimate or measurement for the same memory boundary. For the model's derivation and original examples, see [The Roofline performance model](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-134.html).

```text
Throughput ≤ min(peak operations/s, effective bytes/s × operations/byte)
```

### Estimate arithmetic intensity

Start with a logical tensor model. Count one read of the dominant INT8 input and filter tensors and one write of the INT32 output. The zero bias and zero-point constants are excluded from this simplified estimate because their 1,026 bytes do not materially change the result.

| Tensor traffic | Logical bytes |
| --- | ---: |
| Input read | 1,320,960 |
| Filter read | 819,200 |
| Output write | 8,388,608 |
| Total | 10,528,768 |

Divide the operations per dispatch by the total logical bytes to get the arithmetic intensity \(I\).

\[
I = \frac{13{,}421{,}772{,}800}{10{,}528{,}768}
\approx 1{,}274.8\ \text{operations/byte}
\]

### How much bandwidth does the example need?

To reach the compute peak \(P_{\mathrm{peak}}\), the bandwidth \(B\) must satisfy \(B \times I \ge P_{\mathrm{peak}}\). Divide both sides by \(I\) to find the minimum bandwidth.

\[
B_{\min} = \frac{P_{\mathrm{peak}}}{I}
\]

For the worked example of eight neural accelerators at the 1 GHz reference clock, the theoretical peak is 16.384 TOPS, or \(16.384 \times 10^{12}\) operations per second. Dividing operations per second by operations per byte gives bytes per second.

\[
B_{\min} \approx \frac{16.384 \times 10^{12}}{1{,}274.8}
\approx 12.85 \times 10^9\ \text{bytes/s}
\]

Since 1 GB equals \(10^9\) bytes, this works out to **12.85 GB/s** of logical data movement. The same peak would require more bandwidth if the workload did fewer operations per byte.

To build a device roofline, replace the logical byte estimate with measured traffic at the memory boundary you want to study. Caching, repeated tensor reads, layout conversion, and intermediate writes can all change how many bytes cross that boundary. Do not treat the 12.85 GB/s value as measured DRAM bandwidth.

## What you've learned and what's next

You defined a dense INT8 Conv2D with 13.42 billion mathematical operations per dispatch and estimated its logical arithmetic intensity. These values give you the numerator for effective TOPS and a starting point for reasoning about memory traffic.

Next, you'll check the host tools, select the tested Android NDK, and verify that the phone exposes the required Vulkan extensions.
