---
title: Prepare ExecuTorch, Zephyr, and the Alif E8
description: Check your development tools, prepare the MobileSAM source, and connect the Alif E8 for programming.
weight: 3
layout: learningpathall
---

## Check your development tools

{{% notice Note %}}
These instructions use an Apple silicon Mac and target the Alif E8 DevKit with its MT9M114 camera and the silicon revision specified in the board configuration section below. Other E8 boards may require changes to camera, external flash, display, and programming settings. A separate AppKit adaptation was tested during review; the commands below use the DevKit configuration.
{{% /notice %}}

Use a Bash terminal on macOS. Before creating the workspace, check that your host tools are available:

```bash
python3.12 --version
git --version
cmake --version | head -n 1
ninja --version
printf 'int main() { return 0; }\n' | c++ -std=c++17 -x c++ -fsyntax-only - &&
  printf 'C++17 compiler: OK\n'
```

The output is similar to:

```output
Python 3.12.13
git version 2.54.0
cmake version 4.3.2
1.13.2
C++17 compiler: OK
```

Version numbers can differ, but Python must be 3.12 and the compiler check must succeed. Install any missing tools before continuing.

## Create a workspace

Choose a new directory and set the paths to your installed Zephyr SDK and Alif Security Toolkit:

```bash
export ALIF_WORK="$HOME/mobilesam-alif-e8"
export EXECUTORCH_ROOT="$ALIF_WORK/executorch"
export ZEPHYR_BASE="$ALIF_WORK/zephyr_alif"
export SDK_ALIF="$ALIF_WORK/sdk-alif"
export ZEPHYR_SDK_INSTALL_DIR=/absolute/path/to/zephyr-sdk-0.17.0
export ZEPHYR_TOOLCHAIN_VARIANT=zephyr
export ALIF_SE_TOOLS_DIR=/absolute/path/to/alif-security-toolkit
export JLINK_EXECUTABLE=/absolute/path/to/JLinkExe
export MOBILE_SAM_OUTPUT="$ALIF_WORK/model-and-builds"
export MOBILE_SAM_SOURCE="$MOBILE_SAM_OUTPUT/mobile-sam/source"

mkdir -p "$ALIF_WORK" "$MOBILE_SAM_OUTPUT"
```

Keep these variables available in each terminal you use for the remaining sections.

## Prepare the sample source

Download the [MobileSAM sample patch](../mobilesam-alif-e8.patch) to `$ALIF_WORK/mobilesam-alif-e8.patch`. It adds the camera application and exporter settings used here to the following ExecuTorch revision:

<!-- TODO(author): Confirm the externally hosted locations for both patches and replace the local download links before publication. Include the AppKit/OV5675 adaptation in the external sample distribution, or link its separate port. Retain the current assets until their replacements are available. -->

```bash
git clone https://github.com/pytorch/executorch.git "$EXECUTORCH_ROOT"
cd "$EXECUTORCH_ROOT"
git checkout --detach baafd7e8eaa4ed7f7e1cacaa42db6ae16f247b2d
git apply --check "$ALIF_WORK/mobilesam-alif-e8.patch"
git apply "$ALIF_WORK/mobilesam-alif-e8.patch"
git submodule update --init --recursive
```

The checkout is the upstream base; the patch supplies the sample changes. Use this combination for both export and firmware builds.

Clone the matching Alif repositories:

```bash
git clone https://github.com/alifsemi/zephyr_alif.git "$ZEPHYR_BASE"
git -C "$ZEPHYR_BASE" checkout --detach \
  f002a4d8499c35fc70ec4d5324faa7b01c152c72
git clone https://github.com/alifsemi/sdk-alif.git "$SDK_ALIF"
git -C "$SDK_ALIF" checkout --detach \
  1db82c9d0cc594e2b548a13699e8a4157e6dcd4c
```

Download the [camera driver patch](../alif-e8-camera-display.patch) to `$ALIF_WORK/alif-e8-camera-display.patch`, then apply it. It provides the capture sequencing needed by this sample:

```bash
git -C "$ZEPHYR_BASE" apply --check "$ALIF_WORK/alif-e8-camera-display.patch"
git -C "$ZEPHYR_BASE" apply "$ALIF_WORK/alif-e8-camera-display.patch"
```

The patch checks produce no output when they succeed. A revision mismatch produces an error such as `patch does not apply`; check the checkout rather than forcing the patch.

Also save the [model and programming helper](../prepare_mram_programming.py) as `$ALIF_WORK/prepare_mram_programming.py`:

```bash
export MRAM_HELPER="$ALIF_WORK/prepare_mram_programming.py"
python3.12 "$MRAM_HELPER" --help
```

The output lists the helper's `check-model`, `stage`, `prepare`, and `verify` commands. You'll use them to check the exported files and prepare firmware for programming.

## Set up Python and Zephyr

Create a Python environment and install the patched ExecuTorch source with its Arm dependencies:

```bash
python3.12 -m venv "$ALIF_WORK/.venv"
source "$ALIF_WORK/.venv/bin/activate"
cd "$EXECUTORCH_ROOT"
CMAKE_ARGS=-DEXECUTORCH_BUILD_MLX=OFF CMAKE_GENERATOR=Ninja \
  ./install_executorch.sh --minimal --optional-dependency ethos_u
python -m pip install torchvision==0.28.0 timm==1.0.7 west==1.5.0 fdt
```

Disabling MLX avoids building an unrelated Apple GPU backend and its Metal toolchain dependency. The installer supplies the matching PyTorch, TorchAO, and NPU compiler packages. Keep this environment active for the remaining sections.

Initialize the Zephyr workspace and install its Python requirements:

```bash
cd "$ALIF_WORK"
west init -l "$ZEPHYR_BASE"
west update
python -m pip install -r "$ZEPHYR_BASE/scripts/requirements-base.txt"
west zephyr-export
python -m pip check
west manifest --freeze --active-only > "$MOBILE_SAM_OUTPUT/west-manifest.yml"
python -m pip freeze > "$MOBILE_SAM_OUTPUT/python-requirements.txt"
```

The dependency check ends with:

```output
No broken requirements found.
```

Run `west init` only when creating the workspace. The two saved dependency lists help you recreate it later.

## Verify the board tools

Check the SDK's version and compiler, then confirm that the programming tools start:

```bash
cat "$ZEPHYR_SDK_INSTALL_DIR/sdk_version"
"$ZEPHYR_SDK_INSTALL_DIR/arm-zephyr-eabi/bin/arm-zephyr-eabi-gcc" --version | head -n 1
west --version
expect -v
(cd "$ALIF_SE_TOOLS_DIR" && ./app-gen-toc --help)
printf 'Exit\n' > "$MOBILE_SAM_OUTPUT/check-jlink.jlink"
"$JLINK_EXECUTABLE" -AutoConnect 0 -NoGui 1 \
  -CommandFile "$MOBILE_SAM_OUTPUT/check-jlink.jlink"
```

The output includes lines similar to:

```output
0.17.0
arm-zephyr-eabi-gcc (Zephyr SDK 0.17.0) 12.2.0
West version: v1.5.0
expect version 5.45
usage: app-gen-toc [-h] ...
SEGGER J-Link Commander V9.36 ...
```

These checks don't program the board. A missing file or command means its installation or path needs attention. Use the [Alif board setup guide](https://learn.arm.com/learning-paths/embedded-and-microcontrollers/alif-image-classification/board-setup/) for initial toolkit and debug setup; its image-classification application is separate from this project.

## Match the configuration to your board

The build commands use the E8 DevKit with its MT9M114 camera as the reference configuration. For the reference DevKit, set the board target, J-Link device, and your working toolkit application configuration:

```bash
export ALIF_BOARD=alif_e8_dk/ae822fa0e5597xx0/rtss_hp
export ALIF_DEVICE=AE822FA0E5597LS0_M55_HP
export ALIF_APP_CONFIG="$ALIF_SE_TOOLS_DIR/build/config/app-cpu-stubs.json"
```

Check the device's silicon revision in the toolkit and choose the application JSON that belongs to your board. The programming helper and supplied writer script currently use this DevKit device; other revisions need matching versions of those tools as well as the sample port.

With power disconnected, check your board's J-Link enable switch and UART selector against its user guide. Connect a data-capable cable to **PRG USB**. On the DevKit, **SW3 (JLOB)** enables J-Link, while **SW4** selects SEUART for toolkit programming or UART4 for application logs. Disconnect power before moving switches.

## What you've accomplished

Your tools can start, the sample and vendor sources are ready, and you've identified the board configuration. Next, export MobileSAM and inspect its masks.
