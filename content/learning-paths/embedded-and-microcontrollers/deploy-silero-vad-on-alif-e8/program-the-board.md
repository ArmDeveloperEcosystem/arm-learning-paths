---
title: Program the Silero firmware on the E8
description: Sign the selected firmware, program it through J-Link, and check independent readbacks before capturing a fresh boot.
weight: 6
layout: learningpathall
---

## Select the J-Link probe

Each firmware embeds its model. You'll program the HP application and its signed boot package into internal MRAM; no external-flash transfer is needed. Start with validation, then repeat for live mode after the probability comparison passes.

Save any existing application you want to keep and close other debugger sessions. Keep the board configuration selected during setup. This procedure replaces application MRAM without updating Security Enclave firmware, OTP, or system MRAM.

List the attached probes:

```bash
printf 'ShowEmuList USB\nExit\n' > "$SILERO_OUTPUT/list-probes.jlink"
"$JLINK_EXECUTABLE" -AutoConnect 0 -NoGui 1 \
  -CommandFile "$SILERO_OUTPUT/list-probes.jlink"
```

Find your board's numeric J-Link serial number and use it in this wrapper:

```bash
export JLINK_SERIAL=REPLACE_WITH_YOUR_PROBE_SERIAL
cat > "$SILERO_OUTPUT/jlink-selected" <<'SH'
#!/bin/sh
case "$JLINK_SERIAL" in
  ''|*[!0-9]*) echo 'Set the numeric JLINK_SERIAL' >&2; exit 2;;
esac
exec "$JLINK_EXECUTABLE" -USB "$JLINK_SERIAL" "$@"
SH
chmod +x "$SILERO_OUTPUT/jlink-selected"
export JLINK_COMMANDER="$SILERO_OUTPUT/jlink-selected"
export ALIF_MRAM_CORE=HP
export ALIF_MRAM_DEVICE="$ALIF_DEVICE"
```

Keep `JLINK_EXECUTABLE` pointing to the actual SEGGER binary. The probe serial is different from the UART port path used for application logs.

Check debug access to application MRAM:

```bash
printf 'H\nMem32 0x80000000 4\nG\nExit\n' \
  > "$SILERO_OUTPUT/check-mram-access.jlink"
"$JLINK_COMMANDER" -Device "$ALIF_MRAM_DEVICE" -If SWD -Speed 4000 \
  -AutoConnect 1 -NoGui 1 -ExitOnError 1 \
  -CommandFile "$SILERO_OUTPUT/check-mram-access.jlink"
```

You should see four hexadecimal words at `80000000`; their values depend on the installed application. If HP can't connect, set `ALIF_MRAM_CORE=HE` and `ALIF_MRAM_DEVICE="${ALIF_DEVICE%_HP}_HE"`, then repeat the read check. Use that fallback only if it can read MRAM. The application still targets HP. Stop if neither connection works.

## Prepare and sign the validation image

Back up the toolkit configuration before generating a separate HP application entry:

```bash
tar -czf "$SILERO_OUTPUT/setools-config-before-silero.tar.gz" \
  -C "$ALIF_SE_TOOLS_DIR" build/config
```

Create `$ALIF_WORK/programming-functions.sh` in a text editor and save the following function in it. It stages the selected firmware, signs it, and prepares the programming files:

```bash
prepare_silero_package() {
  local mode="$1" build="$2"
  case "$mode" in validation|live) ;; *) return 2;; esac
  export SILERO_MODE="$mode"
  export SILERO_BUILD="$build"
  export SILERO_RUN_DIR="$SILERO_OUTPUT/$mode"
  unset MRAM_RUN
  mkdir -p "$SILERO_RUN_DIR" || return
  python "$MRAM_HELPER" stage \
    --mode "$mode" --build "$build" --device "$ALIF_DEVICE" \
    --tools-dir "$ALIF_SE_TOOLS_DIR" --app-config "$ALIF_APP_CONFIG" \
    --output-dir "$SILERO_RUN_DIR" || return
  cp "$SILERO_RUN_DIR/silero-vad-hp.json" \
    "$ALIF_SE_TOOLS_DIR/build/config/silero-vad-hp.json" || return
  (
    cd "$ALIF_SE_TOOLS_DIR" || return
    set -o pipefail
    ./app-gen-toc -f build/config/silero-vad-hp.json \
      2>&1 | tee "$SILERO_RUN_DIR/signing.log"
  ) || return
  python "$MRAM_HELPER" prepare \
    --config "$build/zephyr/.config" \
    --firmware "$ALIF_SE_TOOLS_DIR/build/images/silero-vad-hp.bin" \
    --package "$ALIF_SE_TOOLS_DIR/build/AppTocPackage.bin" \
    --package-map "$ALIF_SE_TOOLS_DIR/build/app-package-map.txt" \
    --app-config "$SILERO_RUN_DIR/silero-vad-hp.json" \
    --programming-core "$ALIF_MRAM_CORE" \
    --output-dir "$SILERO_RUN_DIR/mram-silero" || return
  export MRAM_RUN="$SILERO_RUN_DIR/mram-silero"
}
```

Load the saved file in your programming terminal, with the environment and setup variables active:

```bash
source "$ALIF_WORK/programming-functions.sh"
prepare_silero_package validation "$SILERO_VALIDATION_BUILD"
```

After toolkit signing messages, the output includes lines similar to:

```output
Staged validation for HP at 0x80200000
...
Prepared /your/workspace/model-and-builds/validation/mram-silero/manifest.json; no debugger was launched
```

The helper pads the firmware before signing, checks its board target and selected device, and derives the boot-package address from the toolkit's map. It checks size, alignment, and programming ranges before saving independent copies. Review `silero-vad-hp.json` in the run directory: only its HP entry should differ from your template. Keep the signed files unchanged.

Validation and live runs have separate directories. For a later rebuild, preserve the old run directory under another name before preparing its replacement; the helper won't overwrite a prepared run.

## Program and check both files

Run programming and readback in separate debugger processes:

```bash
(
set -e
test -n "${MRAM_RUN:-}"
device=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["programming_device"])' \
  "$MRAM_RUN/manifest.json")
for script in 01-program.jlink 02-readback-fresh-process.jlink; do
  "$JLINK_COMMANDER" -Device "$device" -If SWD -Speed 4000 \
    -AutoConnect 1 -NoGui 1 -ExitOnError 1 \
    -CommandFile "$MRAM_RUN/$script"
done
python "$MRAM_HELPER" verify --manifest "$MRAM_RUN/manifest.json"
)
```

The verification output includes `"match": true` for both `firmware` and `package`. The fresh process reads physical memory without the download process's cache. Don't proceed with a missing or mismatched readback.

If the fresh connection reports a DAP error after programming, unplug PRG USB, wait five seconds, and reconnect it. Then retry **only the readback and verification**, keeping the selected device variables active:

```bash
"$JLINK_COMMANDER" -Device "$ALIF_MRAM_DEVICE" -If SWD -Speed 4000 \
  -AutoConnect 1 -NoGui 1 -ExitOnError 1 \
  -CommandFile "$MRAM_RUN/02-readback-fresh-process.jlink" &&
python "$MRAM_HELPER" verify --manifest "$MRAM_RUN/manifest.json"
```

A power cycle doesn't replace verification. If the readback differs, check the selected board and package before programming again.

## Capture a fresh application boot

Leave **SW4 on UART4** and use **115200 baud, 8N1**. Open a second terminal and load your workspace paths and Python environment:

```bash
export ALIF_WORK="$HOME/silero-alif-e8"
source "$ALIF_WORK/.venv/bin/activate"
export SILERO_OUTPUT="$ALIF_WORK/model-and-builds"
export SILERO_MODE=validation
export SILERO_RUN_DIR="$SILERO_OUTPUT/$SILERO_MODE"
python -m serial.tools.list_ports
export ALIF_CONSOLE=/dev/cu.replace-with-your-application-uart
python -u -m serial.tools.miniterm "$ALIF_CONSOLE" 115200 --raw \
  2>&1 | tee "$SILERO_RUN_DIR/alif-silero.log"
```

Use your chosen workspace path. With capture running, return to the programming terminal and boot the verified application:

```bash
"$JLINK_COMMANDER" -AutoConnect 0 -NoGui 1 -ExitOnError 1 \
  -CommandFile "$MRAM_RUN/03-reset-probe-only.jlink"
```

This script pulses the reset pin without attaching a CPU, allowing the Security Enclave to boot the signed package. Keep this reset method; a CPU-connected `r` command isn't equivalent.

Wait for `Model executed successfully.` in validation mode. Exit capture with **Ctrl+]** and keep one fresh boot per log. The next section shows the expected result and comparison command.

## What you've accomplished

You've installed the validation firmware, checked both memory readbacks, and captured a fresh run. Next, compare its probabilities, then use the same function to prepare the live application.
