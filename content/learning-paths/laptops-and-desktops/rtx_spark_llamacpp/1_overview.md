---
title: "Understand the CPU inference workflow"
description: "See how the native Arm64 build, verified model, CPU generation, local API, and optional profiling fit together."
weight: 2
draft: true
layout: learningpathall
---

## Overview

This Learning Path uses a native Arm64 build of [llama.cpp](https://github.com/ggml-org/llama.cpp) to run [NVIDIA Nemotron](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16) on the CPU of an [NVIDIA RTX Spark](https://www.nvidia.com/en-gb/products/rtx-spark/) running [Windows on Arm](https://learn.microsoft.com/en-us/windows/arm/overview). Windows identified the tested processor as NVIDIA RTX Spark N1X.

## How the CPU inference workflow fits together

First, build the llama.cpp CPU backend and check that the resulting executables and CPU library are Arm64 binaries. Next, download the selected GGUF model and verify its size and SHA256 against a fixed reference. Run the model with `llama-cli` to generate a bounded answer. Then start `llama-server` with the same CPU build and model, and send a request from a separate client through its loopback HTTP API. Stop the server when you finish.

The optional [Arm Performix](https://learn.arm.com/install-guides/performix/) section attaches to the running server while it handles requests. It shows which native CPU functions received samples during that workload.

For a broader introduction to the NVIDIA GB10 Grace Blackwell platform and its CPU-GPU design, see [Explore Grace Blackwell architecture for efficient quantized LLM inference](/learning-paths/laptops-and-desktops/dgx_spark_llamacpp/1_gb10_introduction/). This tutorial focuses on the tested Windows Arm64 CPU workflow.

## What this tutorial verifies

The checks establish that the tested build produced Arm64 binaries, the verified model generated an answer through the CPU runtime, and a client received a nonempty response from the local API. The optional profile records function samples while requests run. These functional results do not establish production capacity, a minimum memory requirement, an optimal thread count, or a performance advantage over GPU inference.

## Tested configuration

| Component | Tested version |
| --- | --- |
| Windows image | 10.0.28020.2904 |
| Windows PowerShell | 5.1.28000.2904, Arm64 |
| Visual Studio Build Tools 2022 / MSVC tools | 17.14.45 / 14.42.34433 |
| Clang | 19.1.5, Windows Arm64 |
| CMake / Ninja | 3.31.6-msvc6 / 1.12.1 |
| Git for Windows | 2.56.1.windows.1 |
| llama.cpp CPU build | Commit `218c576c89c83293a58d2d6169a93c0ec39c8b1a`; binary version verified; CPU generation completed successfully on this build |
| Optional Arm Performix | GUI 2026.4.2, engine 1.26.0 |

The build section uses the upstream `master` branch rather than a fixed commit. Its recorded build and generation output comes from the tested commit shown above; a newer checkout may produce different values. One Web UI asset download fell back to `latest` during that build. The model page gives the selected GGUF identity and integrity check.

## What you have learned

You have seen how the build, model check, CPU generation, API request, and optional function sampling connect. Start by preparing the native Windows development environment.
