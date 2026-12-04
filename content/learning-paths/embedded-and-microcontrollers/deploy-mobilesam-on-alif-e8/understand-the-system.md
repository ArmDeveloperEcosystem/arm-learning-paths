---
title: Understand the camera and NPU segmentation pipeline
description: Learn why MobileSAM, ExecuTorch, and Zephyr are useful building blocks for segmentation on an embedded camera.
weight: 2
layout: learningpathall
---

## Why run segmentation on an embedded camera?

An image classifier tells you what an image contains. Segmentation goes further: it identifies the pixels that belong to a region. That makes it useful when an application needs to separate an item from its surroundings, measure its outline, or focus later processing on part of a scene.

MobileSAM is a compact version of the Segment Anything Model. You give it an image and a point of interest, and it proposes masks for the region around that point. Running it on the camera's own hardware lets you explore this interaction without sending each frame to a server.

You'll build a live camera application on the Alif Ensemble E8. It captures an image, runs MobileSAM, selects masks, and reports progress through the serial console.

The optional dashboard shows the camera preview with colored masks, inference time, and a selected-region count. The reference image illustrates this display mode; the build used in this Learning Path leaves the display disabled while you establish capture and inference.

![Photo of an Alif E8 display showing the MobileSAM camera preview with colored region masks and cards for inference time and selected-region count#center](alif-live-demo.jpg "Optional MobileSAM dashboard with live segmentation masks")

## Meet the building blocks

The application brings together a model, a deployment framework, an operating system, and the board's processors:

| Building block | Role in the application |
| --- | --- |
| MobileSAM | Proposes segmentation masks around point prompts |
| ExecuTorch | Converts the PyTorch model into a program that can run on the board |
| Arm® Ethos™ neural processing unit (NPU) | Accelerates the model's image encoder and mask decoder |
| Arm® Cortex®-M processor | Prepares camera data, controls inference, and selects masks |
| Zephyr | Provides the application runtime and camera, memory, and serial drivers |

On your development computer, the exporter quantizes the model to reduce its storage and computation needs. The Arm backend and Vela compiler prepare the NPU operations. On the board, ExecuTorch loads that program while Zephyr manages the surrounding application.

## Follow an image through the application

Each camera frame follows the same sequence:

1. **Capture and prepare.** The camera supplies an RGB image. The processor normalizes its pixels and converts them into the integer format expected by the model.
2. **Run inference.** The NPU processes the image and proposes masks around four points spread across it.
3. **Select masks.** The processor filters low-quality, very small, very large, and overlapping proposals.
4. **Report progress.** The serial console shows the frame number, inference time, and selected-mask count before capture starts again.

These masks don't have category labels such as “person” or “dog.” The points select regions, and several points can select the same region. You can therefore see fewer than four masks, or none, for a frame.

## Understand what you can change

The camera image changes at runtime, but this example stores its point prompts in the exported model. To move the points or change the image resolution, export the model again and rebuild the application.

The export produces two files that you'll keep together: an ExecuTorch program (`.pte`) and JSON metadata describing its inputs and preprocessing. The firmware uses the metadata to interpret camera data correctly. You'll store the model in external flash and program the application separately, because the model is much larger than the firmware.

## What you've learned

You know how the model, runtime, and board divide the work, and why changing the prompts needs a new export. Next, check your development tools and prepare the sample source.
