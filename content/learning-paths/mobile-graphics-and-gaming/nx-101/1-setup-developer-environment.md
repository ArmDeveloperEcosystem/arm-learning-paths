---
title: Set up your developer environment
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Check the host tools

You prepare the model and cross-compile on the host; the resulting executable runs on Android.

{{% notice Note %}}
These instructions were tested on macOS with Apple Silicon. You should be able to create a similar setup on any host that supports Bash, Python 3, Git, CMake 3.25 or later, Ninja, Model Converter 0.10.0, Android NDK r29, and ADB.

The prebuilt [Model Converter packages](https://pypi.org/project/ai-ml-sdk-model-converter/0.10.0/#files) and [NDK host toolchains](https://developer.android.com/ndk/guides/other_build_systems) overlap on macOS with Apple Silicon, Linux x86-64, and Windows x86-64. Model Converter 0.10.0 has no Intel macOS wheel, and NDK r29 has no native Linux Arm64 toolchain. Other host setups have not been validated for this Learning Path.
{{% / notice %}}

On another host, install the packages for that OS and CPU architecture and set `ANDROID_NDK_HOME` to your NDK installation. The examples use macOS SDK paths and Unix-style virtual-environment paths. On Windows, use a Bash environment, adapt `.venv/bin/` paths to `.venv/Scripts/`, and use the Python command available in that environment. Confirm that ADB can access the USB-connected phone before continuing.

Check that Bash, Python, Git, CMake, Ninja, and Android Debug Bridge (ADB) are available in your terminal:

```bash
bash --version | head -1
python3 --version
git --version
cmake --version | head -1
ninja --version
adb version
```

The output is similar to this abbreviated host check. Your patch versions and installation paths can differ:

```output
GNU bash, version 3.2.57(1)-release (arm64-apple-darwin25)
Python 3.14.6
git version 2.54.0
cmake version 4.3.2
1.13.2
Android Debug Bridge version 1.0.41
Version 36.0.2-14143358
```

Use CMake 3.25 or later. This workflow was validated with Python 3.14.6. If a command is missing, install the tool before continuing. See the [CMake install guide](/install-guides/cmake/) if you need CMake. ADB is included in [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools); add its `platform-tools` directory to your `PATH`.

## Select the Android NDK

Install the [Android NDK](https://developer.android.com/studio/projects/install-ndk) through the Android SDK tools. Use r29 (`29.0.14206865`) to match the validated build.

Set `ANDROID_NDK_HOME` to the installation you want to use. For r29 in the default macOS SDK location, run:

```bash
export ANDROID_NDK_HOME="$HOME/Library/Android/sdk/ndk/29.0.14206865"
cat "$ANDROID_NDK_HOME/source.properties"
test -f "$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" && echo "Android CMake toolchain found"
```

The properties file reports the installed NDK revision. Confirm it matches the directory you selected. The final check should print:

```output
Android CMake toolchain found
```

Keep this terminal open so that the build uses the selected NDK. If the file is missing, correct the path or finish installing that NDK before continuing.

## Check your phone

Enable **Developer options** and **USB debugging** on the phone. Connect it to your host over USB, accept the debugging prompt, and list the connected devices:

```bash
adb devices -l
```

The output should include a line with the status `device`. The following is an illustrative, shortened example; use the serial number reported for your phone:

```output
List of devices attached
YOUR_DEVICE_SERIAL device
```

An `unauthorized` device needs the USB debugging prompt accepted on the phone. An `offline` device needs its connection restored before continuing.

Replace `YOUR_DEVICE_SERIAL` below with the reported serial number to check the Vulkan extensions exposed by the driver:

```bash
serial=YOUR_DEVICE_SERIAL
adb -s "$serial" shell cmd gpu vkjson |
  grep -E '"extensionName".*"VK_ARM_(tensors|data_graph|data_graph_instruction_set_tosa)"'
```

Check that all three extension names appear: `VK_ARM_tensors`, `VK_ARM_data_graph`, and `VK_ARM_data_graph_instruction_set_tosa`.

The output is similar to this captured device output, with indentation shortened:

```output
"extensionName" : "VK_ARM_tensors",
"extensionName" : "VK_ARM_data_graph",
"extensionName" : "VK_ARM_data_graph_instruction_set_tosa",
```

Extension names are an initial compatibility check. Pipeline creation and execution also depend on the driver’s supported features, instruction sets, and tensor limits. The final device run and numerical check validate this particular graph.

## What you've accomplished and what's next

You've checked the host tools, selected an Android cross-compilation toolchain, and checked the phone connection and driver capabilities. Next, create the project directory and define the MatMul graph.
