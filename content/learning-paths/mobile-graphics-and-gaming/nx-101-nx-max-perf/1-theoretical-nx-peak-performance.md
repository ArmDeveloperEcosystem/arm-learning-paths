---
title: How the NX hardware design determines theoretical peak performance
weight: 2
draft: true
layout: learningpathall
---

The theoretical peak gives you a reference for measuring dense INT8 throughput on Arm NX. It depends on how many NX cores are present, how many multiply-accumulate operations (MACs) each can perform per cycle, and how fast those cycles run. For an introduction to the accelerator, see [Run an INT8 MatMul graph on Mali G2-Ultra NX](../../nx-101/).

## Inputs for the calculation

This example uses the NX configuration for [Xiaomi XRING O3](https://newsroom.arm.com/blog/arm-css-for-mobile-2-smartphones-mobile-gaming).

| Input | Symbol | Value used |
| --- | --- | --- |
| Number of NX cores | \(N\) | 8 |
| Dense INT8 throughput per NX core by design | \(M\) | 1,024 MACs per cycle |
| NX clock frequency | \(f_{\mathrm{NX}}\) | 1 GHz reference clock (\(10^9\) cycles per second) |

## Calculate peak throughput

Count each MAC as two operations, one multiplication and one addition. Divide operations per second by \(10^{12}\) to get TOPS. Enter the NX frequency in hertz.

\[
\text{Peak TOPS} = \frac{N \times M \times f_{\mathrm{NX}} \times 2}{10^{12}}
\]

## Work through the example with 8 NX cores

**One NX core.** At 1 GHz, multiply the MACs per cycle by the cycles per second and convert to TOPS.

\[
\frac{1 \times 1{,}024 \times 10^9 \times 2}{10^{12}} = 2.048\ \mathrm{TOPS}
\]

**Eight NX cores.** With all eight cores operating at their full MAC rate, the theoretical peak at the 1 GHz reference clock is

\[
8 \times 2.048\ \mathrm{TOPS} = 16.384\ \mathrm{TOPS}
\]

The 16.384 TOPS figure assumes a 1 GHz NX clock. In the [phone experiment](../6-run-experiments-on-the-phone/), you calculate Conv2D throughput from GPU execution time.
