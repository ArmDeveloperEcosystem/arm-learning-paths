---
title: Build validation and live microphone firmware
description: Build the two E8 application modes with your exported model and check their target configuration and memory use.
weight: 5
layout: learningpathall
---

## Build the recorded-audio configuration

Both builds combine the Silero application, Zephyr drivers, and ExecuTorch runtime. The first embeds the short recording so you can compare its output with the host reference. The second captures the on-board microphone. Both include the model and display dashboard.

Build the validation configuration for the board selected during setup:

```bash
cd "$EXECUTORCH_ROOT"
west -z "$ZEPHYR_BASE" build \
  -b "$ALIF_BOARD" \
  zephyr/samples/silero-vad-ethosu \
  -d "$SILERO_VALIDATION_BUILD" -- \
  -DZEPHYR_EXTRA_MODULES="$EXECUTORCH_ROOT;$SDK_ALIF" \
  -DPython3_EXECUTABLE="$(command -v python)" \
  -DUSER_CACHE_DIR="$SILERO_OUTPUT/cache" \
  -DEXTRA_CONF_FILE=validation.conf \
  -DET_PTE_FILE_PATH="$SILERO_OUTPUT/silero_vad_ethos_u.pte" \
  -DAUDIO_PATH="$SILERO_OUTPUT/validation.wav"
```

Adding `validation.conf` disables the microphone. After one model run, the dashboard replays the recorded results under **PRERECORDED CLIP**. The animation doesn't run inference again.

## Build the live microphone configuration

Use a separate build directory and omit `EXTRA_CONF_FILE` and `AUDIO_PATH`:

```bash
west -z "$ZEPHYR_BASE" build \
  -b "$ALIF_BOARD" \
  zephyr/samples/silero-vad-ethosu \
  -d "$SILERO_LIVE_BUILD" -- \
  -DZEPHYR_EXTRA_MODULES="$EXECUTORCH_ROOT;$SDK_ALIF" \
  -DPython3_EXECUTABLE="$(command -v python)" \
  -DUSER_CACHE_DIR="$SILERO_OUTPUT/cache" \
  -DET_PTE_FILE_PATH="$SILERO_OUTPUT/silero_vad_ethos_u.pte"
```

Live mode is the application's default. It captures audio continuously and refreshes the dashboard independently. Separate directories prevent settings from one mode carrying into the other. After changing the board, model, or configuration, use fresh directories or repeat the full commands with `-p always`.

## Check memory use and target settings

Near the end of each build, the linker reports memory use. The DevKit live build gives output similar to:

```output
Memory region         Used Size  Region Size  %age Used
           FLASH:      690272 B      3584 KB     18.81%
             RAM:     3611176 B      7424 KB     47.50%
 HOST_PERIPHERAL:          0 GB        16 MB      0.00%
           SRAM0:        750 KB       768 KB     97.66%
```

Your values can differ. Check that linking completes and each region fits. `SRAM0` holds the display framebuffer and has little space remaining; it is separate from application RAM. Keep the supplied memory layout and NPU routing settings when using this exported model.

Check that both firmware files exist, select your board's HP target and NPU, and use the intended input mode:

```bash
python "$MRAM_HELPER" check-builds \
  --build-root "$SILERO_OUTPUT" --board "$ALIF_BOARD"
```

The expected output is:

```output
validation: HP, NPU and display configuration OK
live: HP, NPU and display configuration OK
```

Each build's `zephyr/` directory contains `zephyr.bin` for programming, plus `zephyr.elf` and `zephyr.map` for debugging and memory inspection. The firmware embeds its model, so you won't transfer a separate model to external flash.

## What you've accomplished

You've built both input modes and checked their configuration and memory use. Next, program the validation image and compare its recorded-audio results before installing live mode.
