---
title: How to get closer to theoretical peak performance
weight: 3
draft: true
layout: learningpathall
---

To approach the NX compute peak, choose a workload that does enough useful computation per byte moved and exposes enough independent work to keep the NX cores busy. The Roofline model shows how computation per byte affects the throughput ceiling. [Williams, Waterman, and Patterson's Roofline model](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2008/EECS-2008-134.html)

## Read the Roofline plot

<div style="max-width: 720px; margin-inline: auto; padding: 12px; background-color: #fff;">

![Roofline plot with a rising memory bandwidth limit and a flat compute limit. The two limits meet at the ridge point.#center](example-of-a-roofline-model.svg)

</div>

*Example of a Roofline model* by Giu.natale, reproduced unchanged. [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Example_of_a_Roofline_model.svg) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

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

[See why Conv2D is a useful workload for this experiment](../3-why-conv2d/).
