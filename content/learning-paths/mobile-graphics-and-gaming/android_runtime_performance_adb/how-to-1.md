---
title: Environment setup
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

In this Learning Path shows you wil learn how to build a repeatable runtime-monitoring workflow for a LiteRT-LM application on an Arm-based Android device. You will instrument Google's PhotoTalk sample, collect inference, memory, temperature, and whole-device battery measurements over wireless ADB, and plot the results in JupyterLab.

The power values produced by this workflow are battery-side estimates for the whole device, not isolated measurements of the PhotoTalk process. Availability depends on the counters exposed by the device. Use the results to investigate behavior within a run or across controlled runs, rather than as a cross-device benchmark.

## Create a working directory
Start by creating a working directory to store the files you will use in this example:
```bash
mkdir -p "$HOME/Work"
export WORK="$HOME/Work"
```

Set the base URL for the scripts and configuration files you'll download later:
```bash
export BASE_URL="https://raw.githubusercontent.com/ArmDeveloperEcosystem/arm-learning-paths/main/content/learning-paths/mobile-graphics-and-gaming/android_runtime_performance_adb"
```
Run the commands in the same terminal session, or set `WORK` and `BASE_URL` again if you open a new one.

## Install Android SDK
Install Java 17 and the Android command-line tools with Homebrew. Then install the SDK packages required by PhotoTalk, including Platform Tools (which provides `adb`):
```bash
brew install --cask temurin@17 android-commandlinetools

export ANDROID_HOME="$HOME/Library/Android/sdk"
export PATH="$PATH:$ANDROID_HOME/platform-tools"
mkdir -p "$ANDROID_HOME"

android --sdk="$ANDROID_HOME" sdk install \
  platform-tools \
  "platforms;android-35" \
  "build-tools;35.0.0"
```

Accept the Android SDK licenses when prompted. The PhotoTalk revision used in this Learning Path compiles against Android API level 35.

Verify the installation:
```bash
android --sdk="$ANDROID_HOME" sdk list
java -version
command -v adb
adb --version
```

## Install Perfetto tools for profiling
Perfetto is an open-source system tracing and performance analysis platform. The configuration in this example uses Perfetto to sample PhotoTalk process memory and supported battery counters.

Trace Processor is a C++ library that loads Perfetto traces and provides an SQL interface for querying them.

Download this tool into your working directory:
```bash
mkdir -p "$WORK/tools/perfetto"
curl -fL https://raw.githubusercontent.com/google/perfetto/v59.0/tools/trace_processor \
  -o "$WORK/tools/perfetto/trace_processor"
chmod +x "$WORK/tools/perfetto/trace_processor"

export PERFETTO_TRACE_PROCESSOR="$WORK/tools/perfetto/trace_processor"
"$PERFETTO_TRACE_PROCESSOR" --version
```

The first invocation downloads the pinned native Trace Processor binary for your macOS architecture and caches it locally.

## Install Jupyter Notebook
To create a Jupyter Notebook, install JupyterLab if it is not already:
```bash
brew install jupyterlab
```
Verify the installation:
```bash
jupyter --version
```

With the `jupyter lab` command, you can run a locally hosted web UI for developing Jupyter Notebook files. You will use this to create your analysis pipeline.

## Install Hugging Face Hub
Install the Hugging Face Hub CLI where you will download the LiteRT-LM model from:
```bash
brew install hf
hf version
```

## What you've accomplished and what's next
So far, you have installed all the necessary environment tools and packages which you will need to complete the Learning Path. In the next section you'll use the Android Platform tools to wirelessly connect to a device.
