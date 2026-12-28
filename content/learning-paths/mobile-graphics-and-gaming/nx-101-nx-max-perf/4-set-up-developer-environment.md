---
title: Set up your developer environment
description: Check Model Converter host support, the Android SDK and NDK, and the phone's Android and Vulkan capabilities before building the Conv2D benchmark.
weight: 5
draft: true
layout: learningpathall
---

## Check the host tools

You'll prepare the graph and cross-compile the benchmark on the host. You'll then deploy and run the resulting executable on Android.

[Model Converter 0.10.0](https://pypi.org/project/ai-ml-sdk-model-converter/0.10.0/#files) provides prebuilt packages for these hosts:

| Host OS | CPU architecture |
| --- | --- |
| macOS | Apple silicon (`arm64`) |
| Linux | x86-64 |
| Windows | x86-64 |

These three combinations also have [Android NDK host toolchains](https://developer.android.com/ndk/guides/other_build_systems). Model Converter 0.10.0 does not provide an Intel macOS package, and Android NDK r28c does not provide a native Linux Arm64 host toolchain.

{{% notice Note %}}
This Learning Path was tested on macOS with Apple silicon. The commands use Bash, Unix-style virtual-environment paths, and Python 3.10. On another supported host, adapt the Python command and SDK paths to that environment.
{{% /notice %}}

Check the host OS, CPU architecture, and required tools:

```bash
python3.10 -c 'import platform; print(platform.system(), platform.machine())'
bash --version | head -1
python3.10 --version
git --version
cmake --version | head -1
ninja --version
adb version | head -2
```

Abbreviated output from the validated host is similar to:

```output
Darwin arm64
GNU bash, version 3.2.57(1)-release (arm64-apple-darwin25)
Python 3.10.11
git version 2.54.0
cmake version 3.31.10
1.12.1
Android Debug Bridge version 1.0.41
Version 36.0.2-14143358
```

Your OS and architecture line should match one of the supported combinations in the table. The exact names, patch versions, and installation paths can differ. Use CMake 3.25 or later and Python 3.9–3.12. If a command is missing, install the tool before continuing.

## Check the Android SDK and NDK

Install Android NDK r28c (`28.2.13676358`) and the Android SDK Platform-Tools. For installation options, see the [Android NDK install guide](/install-guides/android-ndk/).

Set `ANDROID_SDK_ROOT` and `ANDROID_NDK_HOME` for the current terminal. The following path is the default Android SDK location on macOS:

```bash
export ANDROID_SDK_ROOT="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-$HOME/Library/Android/sdk}}"
export ANDROID_NDK_HOME="$ANDROID_SDK_ROOT/ndk/28.2.13676358"
test -x "$ANDROID_SDK_ROOT/platform-tools/adb" && echo "Android SDK Platform-Tools found"
grep '^Pkg.Revision' "$ANDROID_NDK_HOME/source.properties"
test -f "$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" && echo "Android CMake toolchain found"
```

The expected output is:

```output
Android SDK Platform-Tools found
Pkg.Revision = 28.2.13676358
Android CMake toolchain found
```

If the files are missing, correct the SDK path or finish installing the NDK before continuing. Keep this terminal open so that the build uses the selected NDK.

## Check the phone

Enable **Developer options** and **USB debugging** on the phone. Connect it to the host over USB, accept the debugging prompt, and list the connected devices:

```bash
adb devices -l
```

The output should include a line with the status `device`, similar to:

```output
List of devices attached
YOUR_DEVICE_SERIAL device
```

An `unauthorized` device needs the USB debugging prompt accepted on the phone. An `offline` device needs its connection restored before continuing.

Select the phone by replacing `YOUR_DEVICE_SERIAL` with the reported serial number. Check that it uses the Arm64 Android ABI and can run a binary built for Android API 35:

```bash
serial=YOUR_DEVICE_SERIAL
abi=$(adb -s "$serial" shell getprop ro.product.cpu.abi | tr -d '\r')
api=$(adb -s "$serial" shell getprop ro.build.version.sdk | tr -d '\r')

if [[ "$abi" == "arm64-v8a" && "$api" -ge 35 ]]; then
  printf 'Android target ready: %s, API %s\n' "$abi" "$api"
else
  printf 'Expected arm64-v8a and API 35 or later; found %s, API %s\n' "$abi" "$api"
  exit 1
fi
```

A successful check prints the phone's actual API level:

```output
Android target ready: arm64-v8a, API 35
```

An API level greater than 35 is also suitable. The benchmark is built for `android-35`, so an older Android version cannot run it.

Next, check the Vulkan extensions exposed by the native driver:

```bash
adb -s "$serial" shell cmd gpu vkjson |
  grep -E '"extensionName".*"VK_ARM_(tensors|data_graph|data_graph_instruction_set_tosa)"'
```

Check that all three extension names appear. Captured output is similar to:

```output
"extensionName" : "VK_ARM_tensors",
"extensionName" : "VK_ARM_data_graph",
"extensionName" : "VK_ARM_data_graph_instruction_set_tosa",
```

Extension names are an initial compatibility check. Pipeline creation, execution, and the numerical output check validate this particular graph.

## What you've accomplished and what's next

You've checked that Model Converter supports the host, selected the tested Android cross-compilation toolchain, and checked the phone's Android and Vulkan capabilities.

Next, you'll create the graph and input tensor, build the benchmark, and run the complete measurement flow.
