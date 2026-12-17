---
title: "Set up the Android and export toolchains"
description: Understand the shared-device NSS pipeline, verify the host tools and prepare the pinned ExecuTorch runtime and exporter.
weight: 2
layout: learningpathall
---

## Why shared GPU resources matter

Neural Super Sampling (NSS) reconstructs a high-resolution frame from a lower-resolution render, depth, motion and data from previous frames. Rendering fewer pixels can leave more time for other work in a frame, but the neural graph must fit into the graphics pipeline without adding unnecessary data transfers or synchronization.

In this workflow, Vulkan shaders prepare the model input and reconstruct the final high dynamic range (HDR) image. An ExecuTorch program runs the neural graph between those stages. If each stage uses separate resources or waits for the CPU, the integration overhead can offset the benefit of rendering at a lower resolution.

You'll use one Vulkan device and application-owned boundary buffers for all three stages. You'll then verify that this design preserves the reference images, removes CPU copies at the model boundary and reduces three queue submissions to one. The timing exercise measures the complete frame pipeline; it doesn't compare NSS with rendering natively at 1920 × 1080.

A compatible Mali driver can map graph operations to available execution resources, including neural accelerator (NX) hardware or shader cores. A successful graph run doesn't establish which resource ran each operation. To identify that mapping, use a profiling workflow such as [Profile neural workloads on Arm GPUs with Streamline](/learning-paths/mobile-graphics-and-gaming/streamline-nx/).

## What you'll build

Build a command-line application that reconstructs a 1920 × 1080 high dynamic range (HDR) frame from a 960 × 540 render. Neural Super Sampling (NSS) uses previous frames, so you'll replay a history reset followed by two frames that reuse earlier results.

You'll compile the INT8 neural network ahead of time (AoT), run it between Vulkan shaders and check that combining three submissions into one preserves all three output images. The application uses Android Debug Bridge (ADB).

The pipeline uses the following components:

| Component | Role in this workflow |
|---|---|
| Quantization-aware trained NSS checkpoint | Supplies the INT8 weights and quantization parameters for the neural upscaler. |
| ExecuTorch Arm VGF backend | Lowers the exported PyTorch graph through Tensor Operator Set Architecture (TOSA) and compiles it ahead of time. |
| VGF file format | Packages the compiled graph and tensor metadata that ExecuTorch embeds in the serialized `.pte` deployment program. |
| Vulkan preprocessing and reconstruction shaders | Convert captured frame data into the model input and turn the model outputs into the HDR frame and temporal history. |
| Shared-device runtime extension | Lets the application bind its buffers when ExecuTorch loads the model's callable Method and submit shader and graph work on one Vulkan device. |

## Check the hardware

Use a Mac with Apple silicon, macOS 14 or later, and an Android device with the Arm Mali G2-Ultra NX GPU. The driver must expose Vulkan 1.3, `VK_ARM_data_graph`, `VK_ARM_tensors`, a queue that supports graphics, compute and data graphs, and the shader features used by NSS, including custom border colors.

## Check the host software

Install Xcode Command Line Tools, Git, Python 3.12, [CMake](https://learn.arm.com/install-guides/cmake/) 3.24 or later, Ninja, Shaderc (`glslc`), FlatBuffers (`flatc`), [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) and [Android NDK](https://learn.arm.com/install-guides/android-ndk/) r30 beta 2. The SDK package identifier for this NDK is `ndk;30.0.15729638`. Use the standard macOS SDK directory.

First, confirm that the host architecture and macOS version match the validated setup:

```bash
uname -m
sw_vers -productVersion
```

Check for every required command before downloading the model:

```bash
missing=0
for tool in git python3.12 cmake ninja glslc flatc adb; do
  if command -v "$tool" >/dev/null; then
    printf 'FOUND  %s\n' "$tool"
  else
    printf 'MISSING %s\n' "$tool"
    missing=1
  fi
done
test "$missing" -eq 0
```

Every line must start with `FOUND`. If the final command returns a nonzero status, install each missing tool before continuing.

Print the installed versions and the Xcode Command Line Tools path:

```bash
xcode-select -p
git --version
python3.12 --version
cmake --version | head -1
ninja --version
glslc --version | head -1
flatc --version
adb version | head -2
```

Confirm Python reports version 3.12 and CMake reports 3.24 or later. Other tool versions can vary.

Select the exact Android NDK revision used by the build and verify its CMake toolchain:

```bash
export ANDROID_NDK_HOME="$HOME/Library/Android/sdk/ndk/30.0.15729638"
grep '^Pkg.Revision' "$ANDROID_NDK_HOME/source.properties"
test -f "$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" && echo "Android CMake toolchain found"
```

Check for `Pkg.Revision = 30.0.15729638-beta2` and `Android CMake toolchain found`.

## Check out the NSS example

The [Arm NX Lab repository](https://github.com/varunchariArm/arm-nx-lab) contains several workflows. Use the [Android example](https://github.com/varunchariArm/arm-nx-lab/tree/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android) at the revision below. This pins the runner, patch, exporter and reference hashes together.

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

The exporter uses the released ExecuTorch 1.6.0 Python package, PyTorch 2.15.0 and Arm Model Converter 0.11.0. It also imports the NSS model architecture and configuration validator from the pinned Model Gym source. The Android runtime uses the newer pinned source revision for shared-device support.

Install the exporter packages in `.aot`. Install the Model Gym Python dependencies in `.cache/nss-python` because their pinned versions differ from packages in the exporter environment. Keeping these dependencies separate also prevents the exporter from changing the runtime build tools.

```bash
python3.12 -m venv .aot
.aot/bin/python -m pip install -r requirements-aot.txt
.aot/bin/python -m pip install --target .cache/nss-python -r models/requirements-nss-host.txt
.aot/bin/python -c 'from importlib.metadata import version; print(version("executorch"))'
```

The second install can report that the Model Gym requirement for Click 8.3.1 conflicts with the Hugging Face Hub package in the active environment. This warning is about the target directory: `.aot` retains Click 8.5.1, while the pinned Model Gym code loads Click 8.3.1 from `.cache/nss-python`.

Expect `1.6.0`. Use the explicit Python paths in each step and keep Python assertions enabled for the export checks.

## What you've accomplished and what's next

You've identified why the frame stages share one Vulkan device, checked the host software and prepared separate pinned environments for the Android runtime and model exporter.

Next, you'll download the NSS checkpoint and captured frames, then compile the graph and shaders.
