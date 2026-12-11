---
title: Set up your developer environment
description: Check your host tools, select the Android NDK, and verify the phone connection and Vulkan extensions before building the MatMul application.
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Check the host tools

You'll prepare the model and cross-compile on the host. You'll then run the resulting executable on Android.

{{% notice Note %}}
These instructions were tested on macOS with Apple Silicon. You should be able to create a similar setup on any host that meets the prerequisite criteria. For more information, see [Prerequisites](/learning-paths/mobile-graphics-and-gaming/nx-101/).

The prebuilt [Model Converter packages](https://pypi.org/project/ai-ml-sdk-model-converter/0.10.0/#files) and [NDK host toolchains](https://developer.android.com/ndk/guides/other_build_systems) overlap on macOS with Apple Silicon, Linux x86-64, and Windows x86-64. Model Converter 0.10.0 has no Intel macOS wheel, and NDK r29 has no native Linux arm64 toolchain. Other host setups haven't been validated for this Learning Path.
{{% / notice %}}

The examples use macOS SDK paths and Unix-style virtual-environment paths. On other hosts, install the packages for that OS and CPU architecture, and set `ANDROID_NDK_HOME` to your NDK installation. On Windows, use a Bash environment, adapt `.venv/bin/` paths to `.venv/Scripts/`, and use the Python command available in that environment. Confirm that Android Debug Bridge (`adb`) can access the USB-connected phone before continuing.

Check that all prerequisite tools are available in your terminal:

```bash
bash --version | head -1
python3 --version
git --version
cmake --version | head -1
ninja --version
adb version
```

Abbreviated host output is similar to:

```output
GNU bash, version 3.2.57(1)-release (arm64-apple-darwin25)
Python 3.14.6
git version 2.54.0
cmake version 4.3.2
1.13.2
Android Debug Bridge version 1.0.41
Version 36.0.2-14143358
```

Your patch versions and installation paths might differ.

This workflow was validated with Python 3.14.6. If a command is missing, install the tool before continuing. For CMake installation instructions, see the [CMake install guide](/install-guides/cmake/).

`adb` is included in [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools). Add its `platform-tools` directory to your `PATH`.

## Select the Android NDK

Install the [Android NDK](https://developer.android.com/studio/projects/install-ndk) through the Android SDK tools. Use r29 (`29.0.14206865`) to match the validated build.

Set `ANDROID_NDK_HOME` to the installation that you want to use. For r29 in the default macOS SDK location, run:

```bash
export ANDROID_NDK_HOME="$HOME/Library/Android/sdk/ndk/29.0.14206865"
cat "$ANDROID_NDK_HOME/source.properties"
test -f "$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" && echo "Android CMake toolchain found"
```

The properties file reports the installed NDK revision. Confirm that it matches the directory that you selected.

The expected output is:

```output
Android CMake toolchain found
```

Keep this terminal open so that the build uses the selected NDK. If the file is missing, correct the path or finish installing that NDK before continuing.

## Check your phone

Enable **Developer options** and **USB debugging** on the phone. Connect it to your host over USB, accept the debugging prompt, and list the connected devices:

```bash
adb devices -l
```

The output should include a line with the status `device`, similar to:

```output
List of devices attached
YOUR_DEVICE_SERIAL device
```

Use the serial number that's reported for your phone.

An `unauthorized` device needs the USB debugging prompt accepted on the phone. An `offline` device needs its connection restored before continuing.

Check the Vulkan extensions that are exposed by the driver, replacing `YOUR_DEVICE_SERIAL` with the reported serial number:

```bash
serial=YOUR_DEVICE_SERIAL
adb -s "$serial" shell cmd gpu vkjson |
  grep -E '"extensionName".*"VK_ARM_(tensors|data_graph|data_graph_instruction_set_tosa)"'
```

Check that all three extension names — `VK_ARM_tensors`, `VK_ARM_data_graph`, and `VK_ARM_data_graph_instruction_set_tosa` — appear.

Captured device output is similar to the following, with indentation shortened:

```output
"extensionName" : "VK_ARM_tensors",
"extensionName" : "VK_ARM_data_graph",
"extensionName" : "VK_ARM_data_graph_instruction_set_tosa",
```

Extension names are an initial compatibility check. Pipeline creation and execution also depend on the supported driver features, instruction sets, and tensor limits. The final device run and numerical check validate this particular graph.

## What you've accomplished and what's next

You've checked the host tools, selected an Android cross-compilation toolchain, and checked the phone connection and driver capabilities.

Next, you'll create the project directory and define the matrix multiplication graph.
