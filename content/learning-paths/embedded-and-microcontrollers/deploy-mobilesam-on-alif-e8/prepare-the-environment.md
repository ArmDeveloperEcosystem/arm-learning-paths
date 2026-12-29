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
export ADAFRUIT_GFX="$ALIF_WORK/Adafruit-GFX-Library"
export ZEPHYR_SDK_INSTALL_DIR=/absolute/path/to/zephyr-sdk-0.17.0
export ZEPHYR_TOOLCHAIN_VARIANT=zephyr
export ALIF_SE_TOOLS_DIR=/absolute/path/to/alif-security-toolkit
export JLINK_EXECUTABLE=/absolute/path/to/JLinkExe
export MOBILE_SAM_OUTPUT="$ALIF_WORK/model-and-builds"
export MOBILE_SAM_SOURCE="$MOBILE_SAM_OUTPUT/mobile-sam/source"

mkdir -p "$ALIF_WORK" "$MOBILE_SAM_OUTPUT"
```

Keep these variables available in each terminal you use for the remaining sections.

## Download example code


Download the pinned directory from the [code-examples repository](https://gitlab.arm.com/learning-code-examples/code-examples/-/tree/489e2a0693f6159ea19cd46e9229c3b752389652/learning-paths/embedded-and-microcontrollers/alif-e8-executorch-examples):

```bash
export CODE_EXAMPLES_REVISION=489e2a0693f6159ea19cd46e9229c3b752389652
export CODE_EXAMPLES_PATH=learning-paths/embedded-and-microcontrollers/alif-e8-executorch-examples
mkdir -p "$ALIF_WORK/code-examples"
curl --fail --location \
  "https://gitlab.arm.com/learning-code-examples/code-examples/-/archive/$CODE_EXAMPLES_REVISION/code-examples-$CODE_EXAMPLES_REVISION.tar.gz?path=$CODE_EXAMPLES_PATH" \
  --output "$ALIF_WORK/code-examples.tar.gz"
tar -xzf "$ALIF_WORK/code-examples.tar.gz" \
  -C "$ALIF_WORK/code-examples" --strip-components=1
export CODE_EXAMPLES_PACKAGE="$ALIF_WORK/code-examples/$CODE_EXAMPLES_PATH"
```

The package contains application, driver, and vendor-manifest patches, an importer, and the shared programming helper. `PATCH-MANIFEST.json` lists every added or modified file and its upstream revision. Model weights and generated firmware are obtained separately. Use a fresh extraction directory when changing the package revision.

## Import the application into the pinned sources

Clone the upstream sources at the revisions expected by this package:

```bash
git clone https://github.com/pytorch/executorch.git "$EXECUTORCH_ROOT"
git -C "$EXECUTORCH_ROOT" checkout --detach baafd7e8eaa4ed7f7e1cacaa42db6ae16f247b2d
git clone https://github.com/alifsemi/zephyr_alif.git "$ZEPHYR_BASE"
git -C "$ZEPHYR_BASE" checkout --detach \
  f002a4d8499c35fc70ec4d5324faa7b01c152c72
git clone https://github.com/alifsemi/sdk-alif.git "$SDK_ALIF"
git -C "$SDK_ALIF" checkout --detach \
  1db82c9d0cc594e2b548a13699e8a4157e6dcd4c
git clone https://github.com/adafruit/Adafruit-GFX-Library.git "$ADAFRUIT_GFX"
git -C "$ADAFRUIT_GFX" checkout --detach \
  8cbe21c0a08d4d55af1784dd9411acd17fce2b76
```

Check the package and import plan before applying it:

```bash
python3.12 "$CODE_EXAMPLES_PACKAGE/install_sources.py" mobilesam \
  --executorch-root "$EXECUTORCH_ROOT" \
  --zephyr-base "$ZEPHYR_BASE" --sdk-alif "$SDK_ALIF" \
  --adafruit-gfx "$ADAFRUIT_GFX"
```

The output is similar to:

```output
Preflight passed: mobilesam; source destination /your/workspace/executorch/zephyr/samples/mobilesam-ethosu
No files changed. Repeat with --apply to install the source.
```

The check verifies package hashes, source revisions, and destination paths. It stops on an existing application or conflicting edits. Apply the checked import, then initialize the source dependencies:

```bash
python3.12 "$CODE_EXAMPLES_PACKAGE/install_sources.py" mobilesam \
  --executorch-root "$EXECUTORCH_ROOT" \
  --zephyr-base "$ZEPHYR_BASE" --sdk-alif "$SDK_ALIF" \
  --adafruit-gfx "$ADAFRUIT_GFX" --apply
git -C "$EXECUTORCH_ROOT" submodule update --init --recursive
export MRAM_HELPER="$CODE_EXAMPLES_PACKAGE/tools/prepare_mram_programming.py"
python3.12 "$MRAM_HELPER" --help
```

The importer applies the MobileSAM support, Alif driver, vendor-manifest, application, and OSPI writer patches to the pinned checkouts. The importer reads the font from the pinned Adafruit checkout and installs its attribution and license with the application. The font data is not bundled in the source package. The shared helper provides the model checks, firmware staging, and readback commands used below. Its `--help` output lists the available commands.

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

The importer patches the vendor manifest to pin all 58 active projects before `west update`. It changes the working copy of `west.yml` while keeping the vendor repository at its pinned commit. Run `west init` only when creating the workspace; keep the saved dependency lists for later reproductions.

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
