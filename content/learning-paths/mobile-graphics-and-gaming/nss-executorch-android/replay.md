---
title: "Run three frames and verify the output"
weight: 5
layout: learningpathall
---

## Select your device

Use the shell runner over Android Debug Bridge (ADB). You don't need to install an APK or interact with the display. Authorize USB or network debugging, then replace the example serial with the value from the first column of the device list.

```bash
adb devices -l
export SERIAL='YOUR_DEVICE_SERIAL'
adb -s "$SERIAL" get-state
adb -s "$SERIAL" shell getprop ro.product.cpu.abilist
adb -s "$SERIAL" shell df -h /data/local/tmp
```

Expect `device`, `arm64-v8a` in the ABI list and at least 200 MB free. The runner checks Vulkan capabilities when it starts.

## Stage your build

```bash
BUNDLE="$PWD/artifacts/nss-main-20261216"
REMOTE=$(adb -s "$SERIAL" shell mktemp -d /data/local/tmp/nss-lab.XXXXXX | tr -d '\r')
echo "$REMOTE"
```

Check that the printed directory begins with `/data/local/tmp/nss-lab.`. Keep that path for cleanup. Define a function so you can repeat the exercise with your own build.

```bash
stage_nss() {
  case "$REMOTE" in /data/local/tmp/nss-lab.??????) ;; *) return 1 ;; esac
  adb -s "$SERIAL" push "$BUNDLE/runtime" "$BUNDLE/assets" "$BUNDLE/SHA256SUMS" "$REMOTE/" &&
  adb -s "$SERIAL" shell "cd '$REMOTE' && sha256sum -c SHA256SUMS && chmod 755 runtime/nss_async_frame_benchmark"
}
stage_nss
```

The device must report `OK` for all files, including `model.pte` and `capture.bin`. If the transfer stops, rerun `stage_nss` and check the hashes again.

## Compare submissions

Use the same model, resident inputs and application allocations for all three runs. Change only how the commands reach the queue. The runner requires a fresh output directory each time.

```bash
run_nss() {
  local mode="$1"
  local result="$2"
  adb -s "$SERIAL" shell "cd '$REMOTE' && LD_LIBRARY_PATH=./runtime ./runtime/nss_async_frame_benchmark assets/model.pte assets/smoke-sequence.json assets/shaders $mode $result resident registered" &&
  adb -s "$SERIAL" pull "$REMOTE/$result" "$result" &&
  python3.12 check.py "$result"
}
run_nss separate first-separate
run_nss combined first-combined
run_nss deferred first-deferred
```

Among the runner logs, look for these three lines.

```output
PASS separate | 3/3 HDR matches | 3 submissions/frame | 0 CPU boundary bytes
PASS combined | 3/3 HDR matches | 1 submissions/frame | 0 CPU boundary bytes
PASS deferred | 3/3 HDR matches | 1 submissions/frame | 0 CPU boundary bytes
```

The checker hashes the packed HDR files on your Mac and compares them with `expected.sha256`. It also reads `pipeline.json` to verify the device identity, registered buffers, waits and host copies. The runner's `executed_quality_unvalidated` status means the external check is still needed.

Exact hashes establish agreement with this reference on the tested setup. A mismatch on another driver needs investigation. Keep the output and first check the model, shader hashes, frame order and history reset. These three frames don't measure perceptual quality or sustained throughput.

## Diagnose startup failures

| Symptom | Check |
|---|---|
| Method load rejects device mode | Register the device before loading the Method. Use lookup_only in the VGF delegate. |
| Required VGF features are unavailable | Confirm support for tensor and graph extensions. Preserve the Vulkan 1.3 and tensor feature queries when adding shader features. |
| Missing vkDestroyInstance | Check that the prepared API returns the Vulkan instance associated with the loaded graph. |
| The runner requests a new output directory | Choose a fresh result name on both the device and the Mac. |

Keep the staged files for the timing exercise. If you stop here, use the cleanup command at the end of the measurement step.
