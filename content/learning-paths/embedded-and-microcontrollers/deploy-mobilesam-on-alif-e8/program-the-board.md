---
title: Program the model and camera application
description: Load MobileSAM into external flash and install its matching camera firmware with verified readbacks.
weight: 6
layout: learningpathall
---

## Plan the two programming steps

The model and application use different storage. First, you'll install a small writer application that transfers the model into external flash. Then you'll replace the writer with the camera application. J-Link programs the application firmware and its signed boot package into the board's internal MRAM.

These commands use the reference DevKit configuration from the setup section. Save any existing application or model data you want to keep, and close other debugger sessions. The procedure replaces application data without updating Security Enclave firmware or system MRAM.

## Build the flash writer

Download the [OSPI writer source](../ospi-writer.zip) to `$ALIF_WORK/ospi-writer.zip`. Extract it and build for the same board as the camera application:

```bash
unzip "$ALIF_WORK/ospi-writer.zip" -d "$ALIF_WORK"
export RECOVERY_SOURCE="$ALIF_WORK/ospi-writer"
west build \
  -d "$MOBILE_SAM_OUTPUT/build-ospi-writer" \
  -p always \
  -b "$ALIF_BOARD" \
  "$RECOVERY_SOURCE" -- \
  -DEXTRA_DTC_OVERLAY_FILE="$SDK_ALIF/snippets/ospi-flash/e8_ospi1.overlay"
```

The writer receives chunks over J-Link, checks their CRC, and compares the programmed flash bytes with the original data. Its flash driver must match your board.

## Select your J-Link probe

List the attached probes:

```bash
printf 'ShowEmuList USB\nExit\n' > "$MOBILE_SAM_OUTPUT/list-probes.jlink"
"$JLINK_EXECUTABLE" -AutoConnect 0 -NoGui 1 \
  -CommandFile "$MOBILE_SAM_OUTPUT/list-probes.jlink"
```

Find your board's numeric J-Link serial number. Use it in this wrapper so every programming command selects the same probe:

```bash
export JLINK_SERIAL=REPLACE_WITH_YOUR_PROBE_SERIAL
cat > "$MOBILE_SAM_OUTPUT/jlink-selected" <<'SH'
#!/bin/sh
case "$JLINK_SERIAL" in
  ''|*[!0-9]*) echo 'Set the numeric JLINK_SERIAL' >&2; exit 2;;
esac
exec "$JLINK_EXECUTABLE" -USB "$JLINK_SERIAL" "$@"
SH
chmod +x "$MOBILE_SAM_OUTPUT/jlink-selected"
export JLINK_COMMANDER="$MOBILE_SAM_OUTPUT/jlink-selected"
export ALIF_MRAM_CORE=HP
export ALIF_MRAM_DEVICE="$ALIF_DEVICE"
```

The probe serial is different from the serial-port path used for console logs. Keep these variables active in your programming terminal.

Check access to application MRAM:

```bash
printf 'H\nMem32 0x80000000 4\nG\nExit\n' \
  > "$MOBILE_SAM_OUTPUT/check-mram-access.jlink"
"$JLINK_COMMANDER" -Device "$ALIF_MRAM_DEVICE" -If SWD -Speed 4000 \
  -AutoConnect 1 -NoGui 1 -ExitOnError 1 \
  -CommandFile "$MOBILE_SAM_OUTPUT/check-mram-access.jlink"
```

You should see four hexadecimal words at `80000000`; their values depend on the installed application. If HP can't connect, the DevKit also supports access through HE: set `ALIF_MRAM_CORE=HE` and `ALIF_MRAM_DEVICE=AE822FA0E5597LS0_M55_HE`, then repeat the check. The application still boots on HP. Stop if neither connection can read MRAM.

If you need to retain the existing DevKit application, save its application-MRAM region before the first download:

```bash
(
set -e
test ! -e "$MOBILE_SAM_OUTPUT/application-mram-before.bin"
cat > "$MOBILE_SAM_OUTPUT/backup-mram.jlink" <<EOF
H
SaveBin "$MOBILE_SAM_OUTPUT/application-mram-before.bin" 0x80000000 0x580000
G
Exit
EOF
"$JLINK_COMMANDER" -Device "$ALIF_MRAM_DEVICE" -If SWD -Speed 4000 \
  -AutoConnect 1 -NoGui 1 -ExitOnError 1 \
  -CommandFile "$MOBILE_SAM_OUTPUT/backup-mram.jlink"
python - <<'PY'
import os
from pathlib import Path
backup = Path(os.environ["MOBILE_SAM_OUTPUT"]) / "application-mram-before.bin"
assert backup.stat().st_size == 0x580000, "Incomplete application-MRAM backup"
PY
)
```

The completed backup is 5,767,168 bytes. This saves application MRAM only; save any needed external-flash data separately.

## Prepare the firmware and boot configuration

Start with the working toolkit application JSON selected during setup. The helper copies it, changes the HP application entry, and pads each firmware image for signing. Other boot entries and device settings stay in the copied configuration.

Back up the toolkit configuration, then stage both applications:

```bash
tar -czf "$MOBILE_SAM_OUTPUT/setools-config-before-mobilesam.tar.gz" \
  -C "$ALIF_SE_TOOLS_DIR" build/config
python "$MRAM_HELPER" stage \
  --build-root "$MOBILE_SAM_OUTPUT" \
  --tools-dir "$ALIF_SE_TOOLS_DIR" \
  --app-config "$ALIF_APP_CONFIG"
```

The expected output is:

```output
Staged ospi-writer-hp for HP at 0x80200000
Staged mobilesam-live-hp for HP at 0x80200000
```

Review the generated `ospi-writer-hp.json` and `mobilesam-live-hp.json` in `$MOBILE_SAM_OUTPUT`. Only their HP application entries should differ from your template. The address comes from the firmware build; changing the JSON doesn't relocate the application.

Create `$ALIF_WORK/programming-functions.sh` in a text editor and save the following function in it. The function signs an application and prepares its programming files:

```bash
prepare_mram_package() {
  local name="$1" build_name="$2"
  local run="$MOBILE_SAM_OUTPUT/mram-$name"
  unset MRAM_RUN
  cp "$MOBILE_SAM_OUTPUT/$name.json" \
    "$ALIF_SE_TOOLS_DIR/build/config/$name.json" || return
  (
    cd "$ALIF_SE_TOOLS_DIR" || return
    set -o pipefail
    ./app-gen-toc -f "build/config/$name.json" \
      2>&1 | tee "$MOBILE_SAM_OUTPUT/$name-gen-toc.log"
  ) || return
  python "$MRAM_HELPER" prepare \
    --config "$MOBILE_SAM_OUTPUT/$build_name/zephyr/.config" \
    --firmware "$ALIF_SE_TOOLS_DIR/build/images/$name.bin" \
    --package "$ALIF_SE_TOOLS_DIR/build/AppTocPackage.bin" \
    --package-map "$ALIF_SE_TOOLS_DIR/build/app-package-map.txt" \
    --app-config "$MOBILE_SAM_OUTPUT/$name.json" \
    --programming-core "$ALIF_MRAM_CORE" \
    --output-dir "$run" || return
  export MRAM_RUN="$run"
}
```

In your programming terminal, with the Python environment and setup variables active, load the file and prepare the writer package:

```bash
source "$ALIF_WORK/programming-functions.sh"
prepare_mram_package ospi-writer-hp build-ospi-writer
```

After signing, the helper prints a message similar to:

```output
Prepared /your/workspace/model-and-builds/mram-ospi-writer-hp/manifest.json; no debugger was launched
```

The helper checks sizes, alignment, and programming ranges before creating the J-Link scripts. It derives the boot package's destination from the toolkit output, so you don't need to copy a package address from another build. If it rejects your package layout, resolve that mismatch before programming. Leave the signed files unchanged.

## Install and check the writer

Append the following function to the same `$ALIF_WORK/programming-functions.sh` file, after `prepare_mram_package`:

```bash
program_prepared_mram() {
  local script device
  test -n "${MRAM_RUN:-}" && test -s "$MRAM_RUN/manifest.json" || return 1
  device=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["programming_device"])' \
    "$MRAM_RUN/manifest.json") || return
  for script in 01-program.jlink 02-readback-fresh-process.jlink; do
    "$JLINK_COMMANDER" -Device "$device" -If SWD -Speed 4000 \
      -AutoConnect 1 -NoGui 1 -ExitOnError 1 \
      -CommandFile "$MRAM_RUN/$script" || return
  done
  python "$MRAM_HELPER" verify --manifest "$MRAM_RUN/manifest.json" || return
  "$JLINK_COMMANDER" -AutoConnect 0 -NoGui 1 -ExitOnError 1 \
    -CommandFile "$MRAM_RUN/03-reset-probe-only.jlink"
}
```

Save the file, then reload it in the same programming terminal and install the prepared writer:

```bash
source "$ALIF_WORK/programming-functions.sh"
program_prepared_mram
```

The helper's output includes `"match": true` for both `firmware` and `package`. These comparisons use a new debugger process so they check physical readback rather than the previous download's cache. The final script pulses the reset pin without attaching a CPU, allowing the board to boot the signed application.

Check that the writer is ready:

```bash
printf 'H\nMem32 0x20080000 8\nG\nExit\n' \
  > "$MOBILE_SAM_OUTPUT/check-writer.jlink"
"$JLINK_COMMANDER" -Device "$ALIF_DEVICE" -If SWD -Speed 4000 \
  -AutoConnect 1 -NoGui 1 -ExitOnError 1 \
  -CommandFile "$MOBILE_SAM_OUTPUT/check-writer.jlink"
```

The expected mailbox output is:

```output
20080000 = 4F535049 00000001 00000000 52454144
20080010 = 00000000 00000000 00000000 00000000
```

The first line identifies this writer and its ready state. Don't start the model transfer if the mailbox is missing or reports an error.

## Transfer the model

Run the writer's transfer script:

```bash
set -o pipefail
expect "$RECOVERY_SOURCE/flash_model.expect" \
  "$MOBILE_SAM_OUTPUT/mobilesam_live_384_grid4_multimask.bin" \
  2>&1 | tee "$MOBILE_SAM_OUTPUT/model-programming.log"
```

Erasing the model region can be silent for several minutes. Leave the process running until transfer completes or it reports an error. The output then shows progress and ends with a message similar to:

```output
Programmed 100% (13317536/13317536 bytes)
Model programmed and verified: 13317536 bytes
```

The byte count must match your model file. CRC, readback, or timeout errors mean the transfer hasn't passed. Use the normal erase for a fresh transfer; don't use `--skip-erase` after an interrupted operation whose state is unknown.

## Install the camera application

Prepare the camera application's own signed package and program it using the same readback checks:

```bash
prepare_mram_package mobilesam-live-hp build-mobilesam-live &&
program_prepared_mram
```

The helper again reports matching firmware and package readbacks. Keep `MRAM_RUN` set to this live application's directory for the console check in the next section.

If only the firmware changes, you can retain an unchanged model in external flash. If you export a different model, transfer the complete new file and rebuild firmware with its matching metadata.

## What you've accomplished

The board has the model in external flash and its matching camera application in MRAM. Next, open the serial console to check capture and repeated inference.
