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

## Get the application and vendor sources

The pinned ExecuTorch checkout supplies the exporter and runtime. Clone it with its build dependencies:

```bash
git clone https://github.com/pytorch/executorch.git "$EXECUTORCH_ROOT"
git -C "$EXECUTORCH_ROOT" checkout --detach \
  12dac4aa042b66a7229e8d7d3af2bdde8c9f262f
git -C "$EXECUTORCH_ROOT" submodule update --init --recursive
```

Download the [E8 Silero application](../silero-alif-e8.zip) to `$ALIF_WORK/silero-alif-e8.zip`. It adds the microphone application, display dashboard, and DevKit configuration to that checkout:

<!-- TODO(author): Verify the Ubuntu host flow before adding Linux to the supported platforms. Confirm permanent external hosting for silero-alif-e8.zip and prepare_mram_programming.py before publication. Keep these local assets and links until replacements are available. -->

```bash
unzip "$ALIF_WORK/silero-alif-e8.zip" -d "$EXECUTORCH_ROOT"
```

Also save the [model and programming helper](../prepare_mram_programming.py) as `$ALIF_WORK/prepare_mram_programming.py`:

```bash
export MRAM_HELPER="$ALIF_WORK/prepare_mram_programming.py"
python3.12 "$MRAM_HELPER" --help
```

The output lists commands for checking model files and builds, staging firmware, preparing programming files, checking readbacks, and summarizing live logs.

Clone the matching Alif board support:

```bash
git clone https://github.com/alifsemi/zephyr_alif.git "$ZEPHYR_BASE"
git -C "$ZEPHYR_BASE" checkout --detach \
  f002a4d8499c35fc70ec4d5324faa7b01c152c72
git clone https://github.com/alifsemi/sdk-alif.git "$SDK_ALIF"
git -C "$SDK_ALIF" checkout --detach \
  1db82c9d0cc594e2b548a13699e8a4157e6dcd4c
```

These revisions provide the board names and drivers used by the application. This audio sample uses the unmodified vendor sources; it doesn't need the MobileSAM camera patch.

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

Run `west init` only when creating the workspace. The saved lists capture dependencies that the vendor manifest can otherwise resolve from moving branches.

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
