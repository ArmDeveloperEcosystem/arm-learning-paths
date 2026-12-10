---
title: Prepare ExecuTorch and the E8 tools
description: Check your development tools, prepare the pinned source and Python environment, and select the matching E8 board configuration.
weight: 3
layout: learningpathall
---

## Check your development tools

Use the Apple silicon Mac from the prerequisites. First, check the host architecture, Python, and build tools:

```bash
uname -m
python3.12 --version
git --version
cmake --version | head -n 1
ninja --version
printf '#include <iostream>\nint main() { std::cout << "C++ toolchain: OK\\n"; }\n' \
  | c++ -x c++ - -o /tmp/silero-toolchain-check
/tmp/silero-toolchain-check
```

The output includes `arm64`, `Python 3.12`, version lines for Git, CMake, and Ninja, and:

```output
C++ toolchain: OK
```

A missing command or compile error means that prerequisite needs attention before you continue.

## Choose a workspace

Create a new workspace and set the paths used throughout the Learning Path. Replace the SDK and programming-tool paths with your installed locations:

```bash
export ALIF_WORK="$HOME/silero-alif-e8"
export EXECUTORCH_ROOT="$ALIF_WORK/executorch"
export ZEPHYR_BASE="$ALIF_WORK/zephyr_alif"
export SDK_ALIF="$ALIF_WORK/sdk-alif"
export ADAFRUIT_GFX="$ALIF_WORK/Adafruit-GFX-Library"
export SILERO_OUTPUT="$ALIF_WORK/model-and-builds"
export SILERO_VALIDATION_BUILD="$SILERO_OUTPUT/build-validation"
export SILERO_LIVE_BUILD="$SILERO_OUTPUT/build-live"
export ZEPHYR_SDK_INSTALL_DIR=/absolute/path/to/zephyr-sdk-0.17.0
export ZEPHYR_TOOLCHAIN_VARIANT=zephyr
export ALIF_SE_TOOLS_DIR=/absolute/path/to/alif-security-toolkit
export JLINK_EXECUTABLE=/absolute/path/to/JLinkExe
mkdir -p "$ALIF_WORK" "$SILERO_OUTPUT"
```

Keep these variables available in your working terminal. If you open another terminal, load the same values there.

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
git -C "$EXECUTORCH_ROOT" checkout --detach 12dac4aa042b66a7229e8d7d3af2bdde8c9f262f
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
python3.12 "$CODE_EXAMPLES_PACKAGE/install_sources.py" silero \
  --executorch-root "$EXECUTORCH_ROOT" \
  --zephyr-base "$ZEPHYR_BASE" --sdk-alif "$SDK_ALIF" \
  --adafruit-gfx "$ADAFRUIT_GFX"
```

The output is similar to:

```output
Preflight passed: silero; source destination /your/workspace/executorch/zephyr/samples/silero-vad-ethosu
No files changed. Repeat with --apply to install the source.
```

The check verifies package hashes, source revisions, and destination paths. It stops on an existing application or conflicting edits. Apply the checked import, then initialize the source dependencies:

```bash
python3.12 "$CODE_EXAMPLES_PACKAGE/install_sources.py" silero \
  --executorch-root "$EXECUTORCH_ROOT" \
  --zephyr-base "$ZEPHYR_BASE" --sdk-alif "$SDK_ALIF" \
  --adafruit-gfx "$ADAFRUIT_GFX" --apply
git -C "$EXECUTORCH_ROOT" submodule update --init --recursive
export MRAM_HELPER="$CODE_EXAMPLES_PACKAGE/tools/prepare_mram_programming.py"
python3.12 "$MRAM_HELPER" --help
```

The importer applies the Silero application and vendor-manifest patches without applying the MobileSAM camera patches. The importer reads the font from the pinned Adafruit checkout and installs its attribution and license with the application. The font data is not bundled in the source package. The shared helper provides the model checks, firmware staging, and readback commands used below. Its `--help` output lists the available commands.

## Set up Python and Zephyr

Create a separate environment for this sample, even if you already have a MobileSAM workspace. The two samples use different package versions:

```bash
python3.12 -m venv "$ALIF_WORK/.venv"
source "$ALIF_WORK/.venv/bin/activate"
python -m pip install "torch==2.14.0" \
  --index-url https://download.pytorch.org/whl/cpu
python -m pip install "executorch[ethos_u]==1.5.1" \
  "torchao==0.18.0" "cmake<4" "west==1.5.0" fdt pytest
python -m pip install -r "$ZEPHYR_BASE/scripts/requirements-base.txt"
python -m pip check
```

The dependency check ends with:

```output
No broken requirements found.
```

The installed package supplies host export tools; the checkout supplies the example and board runtime. Keep this environment active. Avoid running the checkout's general dependency installer over these pinned packages.

Initialize the Zephyr workspace and save its resolved dependencies:

```bash
cd "$ALIF_WORK"
west init -l "$ZEPHYR_BASE"
west update
west zephyr-export
west manifest --freeze --active-only > "$SILERO_OUTPUT/west-manifest.yml"
python -m pip freeze > "$SILERO_OUTPUT/python-requirements.txt"
```

The importer patches the vendor manifest to pin all 58 active projects before `west update`. It changes the working copy of `west.yml` while keeping the vendor repository at its pinned commit. Run `west init` only when creating the workspace; keep the saved lists for later reproductions.

## Verify the board tools

Check the SDK compiler and confirm that the programming tools start:

```bash
cat "$ZEPHYR_SDK_INSTALL_DIR/sdk_version"
"$ZEPHYR_SDK_INSTALL_DIR/arm-zephyr-eabi/bin/arm-zephyr-eabi-gcc" --version | head -n 1
west --version
(cd "$ALIF_SE_TOOLS_DIR" && ./app-gen-toc --help)
printf 'Exit\n' > "$SILERO_OUTPUT/check-jlink.jlink"
"$JLINK_EXECUTABLE" -AutoConnect 0 -NoGui 1 \
  -CommandFile "$SILERO_OUTPUT/check-jlink.jlink"
```

The output includes lines similar to:

```output
0.17.0
arm-zephyr-eabi-gcc (Zephyr SDK 0.17.0) 12.2.0
West version: v1.5.0
usage: app-gen-toc [-h] ...
SEGGER J-Link Commander V9.36 ...
```

These checks don't program the board. Use the [Alif board setup guide](https://learn.arm.com/learning-paths/embedded-and-microcontrollers/alif-image-classification/board-setup/) for initial toolkit and debug setup.

## Select your board configuration

Use the E8 DevKit configuration with its on-board microphones and MW405 display:

```bash
export ALIF_BOARD=alif_e8_dk/ae822fa0e5597xx0/rtss_hp
export ALIF_DEVICE=AE822FA0E5597LS0_M55_HP
```


Choose the Security Toolkit application JSON that belongs to your actual board:

```bash
export ALIF_APP_CONFIG=/absolute/path/to/your-working-hp-application.json
test -s "$ALIF_APP_CONFIG"
```

Use a signed HP application configuration with the correct **DEVICE** settings. The supplied helper supports a single user-managed HP image; a template with additional user-managed AP or HE images needs a separately checked programming procedure. Keep your existing device settings and any vendor-managed configuration. Selecting a J-Link device name doesn't configure the toolkit's silicon revision.

With board power disconnected, enable on-board J-Link and set **SW4 to UART4** for application logs. On the DevKit, **SW3 (JLOB)** enables J-Link. Connect the **PRG USB** port with a data cable. See the [DevKit user guide](https://alifsemi.com/download/AUGD0023) for switch locations. This workflow uses SWD programming, so SW4 can stay on UART4.

## What you've accomplished

Your tools can start, the source and Python environment are ready, and you've selected the board configuration. Next, export Silero VAD and its recorded-audio reference.
