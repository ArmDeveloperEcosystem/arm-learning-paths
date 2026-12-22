---
title: How to get closer to theoretical peak performance
description: Use the Roofline model to understand how arithmetic intensity and memory traffic limit dense INT8 throughput.
weight: 3
draft: true
layout: learningpathall
---

To approach the neural accelerator compute peak, choose a workload that does enough useful computation per byte moved and exposes enough independent work to keep the accelerators busy. The [Roofline model](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-134.html) shows how computation per byte affects the throughput ceiling.

## Read the Roofline plot

![Roofline plot with a rising memory bandwidth limit and a flat compute limit. The two limits meet at the ridge point.#center](example-of-a-roofline-model.svg)

*Example of a Roofline model* by Giu.natale, adapted with a white background for dark-mode legibility. [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Example_of_a_Roofline_model.svg) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

On the rising part of the curve, memory bandwidth sets the ceiling. At fixed bandwidth, moving right by increasing arithmetic intensity raises that ceiling. The flat part begins at the **ridge point**, where the bandwidth and compute ceilings meet. The plot uses floating-point units. For dense INT8 on NX, use operations per second and operations per byte.

## Calculate arithmetic intensity

Arithmetic intensity \(I\) is the useful work divided by traffic across the memory boundary you want to study. Count each MAC as two operations, as in the peak calculation.

\[
I = \frac{\text{useful operations}}{\text{bytes transferred}}
\]

The Roofline model bounds the throughput \(P\), where \(P_{\mathrm{peak}}\) is the compute peak and \(B\) is the bandwidth ceiling in bytes per second.

\[
P \le \min(P_{\mathrm{peak}}, B \times I)
\]

For a DRAM roofline, count bytes that reach DRAM and use a bandwidth estimate or benchmark for that same boundary. The ridge point is at \(I = P_{\mathrm{peak}} / B\).

## Apply this to NX

For a fixed workload and fixed hardware memory bandwidth, look for ways to reuse the data you transfer so that each byte moved supports more useful computation. For example, a Conv2D implementation can reuse a filter tile across several output positions. If it halves traffic across the memory boundary, it doubles arithmetic intensity at that boundary.

## What you've learned and what's next

You can now distinguish the compute ceiling from the bandwidth ceiling and calculate the arithmetic intensity needed to move between them.

Next, you'll define a Conv2D workload with enough reuse and independent work to exercise the neural accelerators.
