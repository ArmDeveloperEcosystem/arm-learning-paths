---
title: "Understand the RTX Spark CPU inference workflow"
description: "Understand the CPU inference workflow, the tested RTX Spark platform, prerequisites, and software versions."
weight: 2
draft: true
layout: learningpathall
---

Build a native Arm64 version of [llama.cpp](https://github.com/ggml-org/llama.cpp), run [NVIDIA Nemotron](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16) locally on the CPU, and make the model available through a local API.

This Learning Path was validated on NVIDIA RTX Spark running [Windows on Arm](https://learn.microsoft.com/en-us/windows/arm/overview). The same CPU inference workflow can be adapted to other Windows on Arm devices, using a compatible build and model settings suited to the device's capabilities and available memory. The configuration and results shown here were tested on RTX Spark.

## Who is this for?

Developers who want a practical route from a source build to a working CPU-based language-model application on RTX Spark, or a reference workflow to adapt to another Windows on Arm device. Windows identified the tested processor as NVIDIA RTX Spark N1X.

## Why use the CPU for local inference?

The Arm CPU can execute the language model itself, in addition to running the application around it. A CPU implementation gives you a local inference route that does not require a CUDA build or a CUDA Toolkit. You can develop prompts, inspect generated text and connect a client to the model using the same Windows development environment.

This path demonstrates that capability with a Q8_0 GGUF file of approximately 33.6 GB. You will first generate a bounded response, then reuse the CPU model through a loopback HTTP API. The optional profiling section shows where a real CPU inference workload recorded function samples, so you can connect the working application to the native computation behind it.

This is a functional tutorial. Its results establish model generation, API operation and CPU function sampling on the tested system. They do not establish production capacity, a minimum memory requirement or an optimal thread count.

## What will you learn?

- Prepare an Arm64 Windows compiler environment.
- Build llama.cpp with its CPU backend and inspect the resulting Arm64 binaries.
- Download and independently verify the selected Nemotron GGUF.
- Generate an answer on the CPU using a bounded command.
- Expose the CPU model to a local application through an HTTP API.
- Optionally use Arm Performix to interpret CPU function hotspots.
- Stop the temporary model server and check that its endpoint has closed.

This Learning Path is self-contained. Its prerequisites, model preparation, execution, checks and cleanup are described here; completion of another Learning Path is not required.

## Prerequisites

- Access to an NVIDIA RTX Spark running Windows on Arm and permission to install development tools. For another Windows on Arm device, check the CPU build target, memory and tool compatibility before adapting these steps.
- Familiarity with PowerShell, source builds and HTTP requests.
- Disk space for a 33,585,500,064-byte model file, plus the compiler tools, source and build outputs.
- Available memory for the model, runtime buffers, context and operating system. The model-file size is not a RAM requirement; a minimum or peak RAM requirement was not measured.
- Internet access for downloading tools, source and model weights. After preparation, the example sends inference requests to the local machine.
- Optional profiling: an installed Performix application and a working loopback SSH connection to the Windows target, as described in the optional profiling section. The CPU CLI and API steps do not require SSH.

The commands use **Windows PowerShell**, whose prompt begins with `PS`. Short operations are shown directly. For longer programs, the page gives a filename and the complete code to paste into a text editor, followed by a separate command to run the saved file. All tutorial programs and the model-reference configuration are included in full in the pages; create the named files from those code blocks. No hosted helper files or script downloads are required. Run each operation and its following check separately. A check may inspect the exit status of the immediately preceding operation; do not insert another native command between them. Keep a terminal open when the instructions tell you to reuse its variables.

The example work directory is `C:\llama-cpu`. Choose a new writable directory for your own checkout; your values will differ if you use another location. Do not run a second build just because you are reading this path with an already working installation: reuse your existing binaries and substitute their actual paths.

## Read in order

1. [Prepare Windows and identify the Arm CPU](/learning-paths/laptops-and-desktops/rtx_spark_llamacpp/2_prepare_windows/)
2. [Build llama.cpp for the Arm CPU](/learning-paths/laptops-and-desktops/rtx_spark_llamacpp/3_build_cpu/)
3. [Run Nemotron on the CPU](/learning-paths/laptops-and-desktops/rtx_spark_llamacpp/4_run_nemotron/)
4. [Serve the CPU model through a local API](/learning-paths/laptops-and-desktops/rtx_spark_llamacpp/5_local_api/)
5. [Optional: inspect CPU hotspots with Arm Performix](/learning-paths/laptops-and-desktops/rtx_spark_llamacpp/6_performix/)
6. [Stop the server and review the CPU workflow](/learning-paths/laptops-and-desktops/rtx_spark_llamacpp/7_cleanup_and_next_steps/)

## Tested software

| Component | Tested version |
| --- | --- |
| Windows image | 10.0.28020.2904 |
| Windows PowerShell | 5.1.28000.2904, Arm64 |
| Visual Studio Build Tools 2022 | 17.14.45 |
| MSVC tools selected by the developer shell | 14.42.34433 |
| Clang | 19.1.5, Windows Arm64 |
| CMake / Ninja | 3.31.6-msvc6 / 1.12.1 |
| Git for Windows | 2.56.1.windows.1 |
| llama.cpp | Build 12826, commit `8e23278c7c36f4429fb237467d50e2935a91e655` |
| Optional Arm Performix | GUI 2026.4.2, engine 1.26.0 |

The source commit is fixed in the build section. One Web UI asset download fell back to `latest` in the tested build, so the source pin alone does not fix every downloaded dependency.

## What you have learned

You have identified a CPU-based route to local model execution, an application API and function-level profiling on Windows Arm64. Start by preparing the native development environment.
