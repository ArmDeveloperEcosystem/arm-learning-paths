---
title: Build the camera application
description: Build the Zephyr camera application with your exported MobileSAM model and check that it fits in memory.
weight: 5
layout: learningpathall
---

## Build with your exported model

The build combines the camera application, Zephyr drivers, and ExecuTorch runtime. It uses your model's metadata to configure image preparation and checks that the model can run on the NPU.

Build the reference DevKit configuration selected in the setup section:

```bash
cd "$EXECUTORCH_ROOT"
west build \
  -d "$MOBILE_SAM_OUTPUT/build-mobilesam-live" \
  -p always \
  -b "$ALIF_BOARD" \
  "$EXECUTORCH_ROOT/zephyr/samples/mobilesam-ethosu" -- \
  -DZEPHYR_EXTRA_MODULES="$EXECUTORCH_ROOT;$SDK_ALIF" \
  -DSDK_ALIF="$SDK_ALIF" \
  -DEXTRA_CONF_FILE="$EXECUTORCH_ROOT/zephyr/samples/mobilesam-ethosu/headless.conf" \
  -DEXTRA_DTC_OVERLAY_FILE="$EXECUTORCH_ROOT/zephyr/samples/mobilesam-ethosu/boards/headless.overlay" \
  -DET_PTE_FILE_PATH="$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.pte" \
  -DMODEL_METADATA_PATH="$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.json" \
  -DPython3_EXECUTABLE="$(command -v python)"
```

The hosted sample enables its experimental dashboard by default. Both `headless` fragments above select the camera/NPU/UART mode used by this Learning Path. CMake generates the firmware metadata from the JSON and checks the model's operators and working-memory needs. The reference sample selects the MT9M114 camera and the E8's Arm® Ethos™-U85 NPU. The display stays disabled.

## Check memory use

Near the end of the build, the linker reports memory use. The output is similar to:

```output
Memory region         Used Size  Region Size  %age Used
           FLASH:      171268 B      3584 KB      4.67%
             RAM:     7580640 B      7424 KB     99.72%
```

Your values can differ. Check that the build completes and each used size fits its region. RAM is close to capacity in this configuration, so adding buffers or increasing the image size needs another memory check.

The model stays in external flash; it isn't embedded in the firmware binary. Its temporary calculations still need RAM. If CMake reports insufficient scratch memory, compare the model's requirement with the allocator settings in `prj.conf` before increasing a pool. Enlarging one pool can cause the complete application to exceed RAM.

## Check the target configuration

Verify that the generated configuration selects the intended processor and NPU, with the display disabled:

```bash
python - <<'PY'
import os
from pathlib import Path

config = (Path(os.environ["MOBILE_SAM_OUTPUT"]) /
          "build-mobilesam-live/zephyr/.config").read_text().splitlines()
for setting in ("CONFIG_RTSS_HP", "CONFIG_ARM_ETHOS_U85_256"):
    assert f"{setting}=y" in config, f"Missing {setting}"
for setting in ("CONFIG_MOBILESAM_DISPLAY", "CONFIG_DISPLAY", "CONFIG_MIPI_DSI"):
    assert f"{setting}=y" not in config, f"Unexpected {setting}"
print("Camera and NPU configuration: OK; display disabled")
PY
```

The expected output is:

```output
Camera and NPU configuration: OK; display disabled
```

The files you'll use next are in `$MOBILE_SAM_OUTPUT/build-mobilesam-live/zephyr/`. `zephyr.bin` is the application image, while `zephyr.elf` and `zephyr.map` help diagnose build and memory issues.

The sample also contains an experimental dashboard configuration. Leave it disabled for this workflow: its display path has unresolved DSI link errors. You can investigate it later without changing the model export.

## What you've accomplished

You've built the camera application and checked its target and memory use. Next, program the model and firmware onto the board.
