---
title: From benchmark to real-world applications
description: Relate operator-level Conv2D throughput to complete frame-time, image-quality, synchronization, and data-movement measurements.
weight: 7
draft: true
layout: learningpathall
---

Use the Conv2D benchmark to establish how much INT8 compute throughput your NX device can deliver for a workload with substantial reuse. In a real-world application, start by finding which operators and data transfers dominate request latency or frame time. Pick representative inputs, shapes, and operating conditions before you compare changes.

## Measure frame time with neural upscaling

[Infinity Nikki 3.0](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/arm-and-infinity-nikki-bring-neural-upscaling-to-mobile-gaming-) uses Arm Neural Super Sampling (NSS) on supported mobile devices. Imagine the camera moving past a character in an embroidered outfit. The game renders the scene at a lower resolution to reduce shading work. On [Arm Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx), NSS uses a neural network accelerated by NX to reconstruct a higher-resolution image. As you watch the character move, check whether the embroidery stays sharp or starts to flicker.

For a game targeting 60 frames per second, each frame has a budget of about **16.67 ms**. The Conv2D benchmark tells you how fast NX can run one operator. To find out whether upscaling helps your game meet that budget, compare two runs of the same scene.

1. Render at the target display resolution with NSS disabled. Record the time to render each complete frame.
2. Replay the same camera path at a lower internal resolution with NSS enabled. Keep the display resolution and other graphics settings fixed.
3. Compare how often frames exceed 16.67 ms. Include the upscaling pass and synchronization in the measurement, and check fine details in motion.

If the frame trace shows a copy between rendering and upscaling, check whether the upscaler can read the renderer's output directly. The shader cores and neural accelerators share the GPU memory system, so reusing that resource can reduce data movement. Repeat the comparison to measure the effect on frame time.

## What you've learned

The Conv2D benchmark isolates one compute-dense operator and provides a repeatable effective-throughput measurement. A real application adds model structure, synchronization, memory traffic, graphics work, and quality requirements. Use frame time and visual stability—not operator TOPS alone—to decide whether a neural graphics change improves the application.
