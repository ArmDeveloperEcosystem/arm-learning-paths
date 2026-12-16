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

On the reference Android device, all nine packed HDR images matched their reference hashes. The separate path used three submissions and three waits per frame. Combined and deferred execution each used one submission and one wait. Compare your checker output with the results from that run.

```output
PASS separate | 3/3 HDR matches | 3 submissions/frame | 0 CPU boundary bytes
PASS combined | 3/3 HDR matches | 1 submission/frame | 0 CPU boundary bytes
PASS deferred | 3/3 HDR matches | 1 submission/frame | 0 CPU boundary bytes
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

## Review the reference checks

Each digest covers one packed linear HDR frame. The checker also validates the allocation and submission counts for the selected mode.

<details>
<summary><code>check.py</code></summary>

```python
"""Check a pulled NSS result folder."""
import hashlib
import json
from pathlib import Path
import sys

def check(ok, message):
    if not ok:
        raise SystemExit("FAIL " + message)

folder = Path(sys.argv[1])
data = json.loads((folder / "pipeline.json").read_text())
mode = data["execution_mode"]
count = {"separate": 3, "combined": 1, "deferred": 1}[mode]
check(data["backend"] == "VgfBackend" and data["shared_device_verified"], "device")
check(data["boundary_zero_cpu_copy"] and data["boundary_host_copy_bytes_per_frame"] == 0, "CPU copy")
check(data["allocation_mode"] == "registered" and data["allocation_stats"] ==
      dict(application_boundary_bindings=3, owned_boundary_allocations=0, owned_boundary_bytes=0), "allocation")
check(len(data["frames"]) == 3 and all(
    f["frame_submission_count"] == f["frame_wait_count"] == count for f in data["frames"]), "submission count")
expected = (Path(__file__).parent / "expected.sha256").read_text().splitlines()
check(len(expected) == 3, "reference count")
for line in expected:
    digest, name = line.split()
    check(hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest, name)
print(f"PASS {mode} | 3/3 HDR matches | {count} submission{'s' if count != 1 else ''}/frame | 0 CPU boundary bytes")
```

</details>

<details>
<summary><code>expected.sha256</code></summary>

```text
3a48b9b8e52641a58e27851d35c82ca8a387576b88ce1cf8285c91c710960cd3  frame-000-linear-r11g11b10.bin
036a90593e3852f493311740cc182d51dcb5400edb799904916568d9f3ffad54  frame-001-linear-r11g11b10.bin
d4e55965c5542eef84ed8e783ecc92f57a77acebc97b01306c512119b05f80f3  frame-002-linear-r11g11b10.bin
```

</details>
