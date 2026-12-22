---
title: Build the inspection application with CMake
description: Use CMake to build the gear inspection example on the Arm Zena CSS Linux guest so you can start the inspection services.
weight: 4
layout: learningpathall
---

## Clone the inspection example

In the Zena dashboard terminal, clone the example repository and enter the demo directory:

```bash
cd /root
git clone https://gitlab.arm.com/learning-code-examples/code-examples.git &&
cd code-examples/learning-paths/automotive/visual-inspection-with-siemens-ana
```

## How the inspection works

![The inspection application reads V4L2 frames from /dev/video0 and crops each gear to a JPEG image. The worker sends the crop and prompt to Qwen over HTTP. The dashboard serves the prediction through GET /api/results.#center](inspection-pipeline.png "From virtual camera frames to inspection results")

The example captures one gear at a time. The code in `inspection/gear_capture.cpp` detects a gear on the belt and crops its image. The Python worker sends the JPEG crop and inspection prompt over HTTP to Qwen on the llama.cpp server. The worker saves the prediction in `result.json`, and the dashboard serves it through `GET /api/results`.

Building the runtime from source enables Arm KleidiAI support for CPU inference.

To adapt the inspection criteria, edit the prompt and accepted conditions in `dashboard/qwen_worker.py`.

## Install CMake for AArch64

In the Zena dashboard terminal, check which version is available. Include `/usr/local/bin` so that the shell can find an existing installation there:

```bash
export PATH="/usr/local/bin:$PATH"
cmake --version
```

If the version is 3.20 or later, continue to [Build the application](/learning-paths/automotive/visual-inspection-with-siemens-ana/build/#build-the-application).

If CMake is missing or older, install version 3.28.6.

In the same terminal, start Bash with `bash` if you're using another shell. Then, run the following block:

```bash
pushd /tmp &&
wget https://github.com/Kitware/CMake/releases/download/v3.28.6/cmake-3.28.6-linux-aarch64.tar.gz &&
mkdir -p /opt /usr/local/bin &&
tar -xzf cmake-3.28.6-linux-aarch64.tar.gz -C /opt &&
ln -sfn /opt/cmake-3.28.6-linux-aarch64/bin/cmake /usr/local/bin/cmake &&
popd
```

This block installs CMake under `/opt`, makes it available in this shell, and returns you to the demo directory.

Verify the installation:

```bash
cmake --version
```

The expected first line of the output is:

```output
cmake version 3.28.6
```

## Build the application

From the demo directory, configure and build the application:

```bash
cmake -S . -B build && cmake --build build --parallel "$(nproc)"
```

CMake uses an existing working `llama-server` or downloads and builds the runtime when needed. Allow a couple of minutes for a fresh build on a 16-vCPU virtual system-on-chip (vSoC).

When CMake successfully builds the runtime from source, the output ends with lines that are similar to:

```output
[100%] Completed 'llama_runtime'
[100%] Built target llama_runtime
```

## What you've accomplished and what's next

You've built the inspection application.

Next, you'll start its services and inspect a gear.
