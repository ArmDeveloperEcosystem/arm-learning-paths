---
title: "Set up the Android and export toolchains"
weight: 2
layout: learningpathall
---

## What will you build?

Build a command-line application that reconstructs a 1920 × 1080 high dynamic range (HDR) frame from a 960 × 540 render. Neural Super Sampling (NSS) uses previous frames, so you'll replay a history reset followed by two frames that reuse earlier results.

You'll compile the INT8 neural network ahead of time (AoT), run it between Vulkan shaders and check that combining three submissions into one preserves all three output images. The application uses Android Debug Bridge (ADB) and needs no APK or display.

## Check the hardware

Use a Mac with Apple silicon, macOS 14 or later, and an arm64 Android device with a compatible Arm Mali GPU. The driver must expose Vulkan 1.3, `VK_ARM_data_graph`, `VK_ARM_tensors`, a queue that supports graphics, compute and data graphs, and the shader features used by NSS, including custom border colors. Android version alone doesn't establish support. You can complete the export, build and host tests without the device.

Install Xcode Command Line Tools, Git, Python 3.12, [CMake](https://learn.arm.com/install-guides/cmake/) 3.24 or later, Ninja, Shaderc (`glslc`), FlatBuffers (`flatc`), [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) and [Android NDK](https://learn.arm.com/install-guides/android-ndk/) 30.0.15729638. Use the standard macOS SDK directory. Check the tools before downloading the model.

```bash
xcode-select -p
command -v git python3.12 cmake ninja glslc flatc adb
test -f "$HOME/Library/Android/sdk/ndk/30.0.15729638/build/cmake/android.toolchain.cmake" && echo "NDK found"
```

Check for seven executable paths and `NDK found`.

## Check out the NSS example

The [Arm NX Lab repository](https://github.com/varunchariArm/arm-nx-lab) contains several workflows. Use the [Android Learning Path example](https://github.com/varunchariArm/arm-nx-lab/tree/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android) at the revision below. This pins the runner, patch, exporter and reference hashes together.

Start from your home directory with a fresh checkout. Keep this terminal open and run the remaining lessons from `examples/nss-android`.

```bash
cd "$HOME"
git clone https://github.com/varunchariArm/arm-nx-lab.git nss-lab
cd nss-lab
git checkout --detach 273ad710b3835b74136911f3e49901683bb66c9d
cd examples/nss-android
git rev-parse HEAD
```

Check that the commit starts with `273ad71`. The repository's top-level guide describes a separate ExecuTorch 1.5.1 workflow.

## Prepare the runtime

Read the [setup script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/prepare.sh) and the [VGF patch](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/patches/nss-shared-io.patch) before running the script once. The upstream runtime supports a shared Vulkan device. The patch adds application buffer registration at Method load and prepared execution for combining shader and graph work. These interfaces are experimental and depend on the pinned runtime revision.

```bash
bash prepare.sh
```

The script fetches the pinned runtime, its submodules, VGF 0.11.0 and FlatBuffers 25.2.10. It applies the local patch once and generates Python bindings for the VGF schema. Check the source revision and patch.

```bash
ET=.cache/nss-dec/src/executorch
git -C "$ET" rev-parse HEAD
git -C "$ET" apply --reverse --check "$PWD/patches/nss-shared-io.patch"
```

Expect `7deb8293656234110e9a499ffcf370016e00452e` and a silent reverse check. The check leaves the patch in place.

## Isolate the Python exporter

The exporter uses the released ExecuTorch 1.6.0 Python package, PyTorch 2.15.0 and Arm Model Converter 0.11.0. The Android runtime uses the newer pinned source revision for shared-device support. Keeping the environments separate prevents the exporter from changing the runtime build tools.

```bash
python3.12 -m venv .aot
.aot/bin/python -m pip install -r requirements-aot.txt
.aot/bin/python -m pip install --target .cache/nss-python -r models/requirements-nss-host.txt
.aot/bin/python -c 'from importlib.metadata import version; print(version("executorch"))'
```

Expect `1.6.0`. Use the explicit Python paths in each step and keep Python assertions enabled for the export checks.
