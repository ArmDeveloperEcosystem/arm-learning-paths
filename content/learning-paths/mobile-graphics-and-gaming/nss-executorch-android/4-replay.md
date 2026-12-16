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

## Compare the original render with the NSS output

**Left** shows the original 960 × 540 color input enlarged with nearest-neighbor sampling. **Right** shows the 1920 × 1080 NSS reconstruction. Both use the same exposure, tone mapping and sRGB conversion. These are display previews of linear HDR data. The left side is the render that the model receives, not a high-resolution ground truth.

![The same restaurant facade appears on both sides with the low-resolution input on the left and the NSS reconstruction on the right#center](frame-002-pair.webp "Frame 2 after two frames of history")

The full-frame previews are reduced for the page. Use the lossless crop below to inspect the thin green window bars and the small curls below the balcony rail. Look for stair steps, broken lines and doubled edges. The curves change visibly between the two views. A smoother contour alone doesn't establish that the model recovered the correct detail.

![Matching crops show blocky curls under the railing on the left and more continuous curved edges on the right#center](frame-002-detail.png "Frame 2 at twice the output pixel size, input on the left and NSS on the right")

<details>
<summary>Compare the reset frame and the first frame with history</summary>

![The first view of the restaurant compares the original input with NSS immediately after the history reset#center](frame-000-pair.webp "Frame 0 with empty history")

![The second view compares the original input with NSS using the previous frame for reconstruction#center](frame-001-pair.webp "Frame 1 with one frame of history")

</details>

The [Arm Neural Graphics Dataset](https://huggingface.co/datasets/Arm/neural-graphics-dataset) provides the scene. The previews combine tone-mapped, resized or cropped inputs and reconstructed outputs. Use and distribution of the dataset and these previews are subject to the [Arm AI Model Community License](../arm-ai-model-community-license.pdf), including the acceptable use provisions in clause 4. The underlying [Amazon Lumberyard Bistro](http://developer.nvidia.com/orca/amazon-lumberyard-bistro) scene ([asset download](https://casual-effects.com/g3d/data10/research/model/bistro/Exterior.zip)) is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Copyright 2017 Amazon Lumberyard.

### Inspect your own frames

Run the preview script on the Mac using the staged capture and the packed HDR files pulled from Android. This step runs after inference and adds no work to the benchmark.

```bash
.aot/bin/python preview.py "$BUNDLE/assets" first-deferred
open first-deferred/previews/frame-002-pair.png
open first-deferred/previews/frame-002-detail.png
```

The script writes four PNGs per frame in `first-deferred/previews`. Open `frame-002-input.png` and `frame-002-nss.png` at native resolution, or inspect the side-by-side pair at 100% zoom. Step through frames 0, 1 and 2 and look for shifted colors or trails along the railing. If both sides look too bright or dark, check the exposure override first. For an exact comparison, use the original `.bin` hashes above.

<details>
<summary><code>preview.py</code></summary>

```python
from pathlib import Path
import json
import math
import sys
import numpy as np
from PIL import Image

assets, results = map(Path, sys.argv[1:])
frames = json.loads((assets / "smoke-sequence.json").read_text())["frames"]
out = results / "previews"
out.mkdir(exist_ok=True)

def display(bits, exposure):
    # The channels share the FP16 exponent bias. Restore the missing low bits.
    rgb = np.stack([((bits >> pos) & mask) << shift
                    for pos, mask, shift in [(0, 2047, 4), (11, 2047, 4), (22, 1023, 5)]], -1)
    linear = rgb.astype("<u2").view("<f2").astype(float)
    if not np.isfinite(linear).all():
        raise ValueError("Non-finite HDR value")
    x = linear * float(exposure)
    y = x / (1 + x)
    srgb = np.where(y <= 0.0031308, 12.92*y, 1.055*y**(1/2.4)-0.055)
    return Image.fromarray(np.rint(srgb.clip(0, 1)*255).astype("uint8"))

def original(frame):
    # Match the runner's round-to-nearest-even conversion from planar FP16.
    data = np.fromfile(assets / "capture.bin", "<u2", 3*540*960, offset=frame["offset"])
    packed = np.zeros((540, 960), dtype=np.uint32)
    for plane, shift, pos in zip(data.reshape(3, 540, 960), (4, 4, 5), (0, 11, 22)):
        v = plane.astype(np.uint32) & 32767
        rounded = (v + (1 << (shift-1)) - 1 + ((v >> shift) & 1)) >> shift
        packed |= np.minimum(rounded, (31 << (10-shift))-1) << pos
    return packed

for i, frame in enumerate(frames):
    name = f"frame-{i:03d}"
    exposure = np.float32(math.exp(frame["exposure_override_log"]))
    hdr = np.fromfile(results / f"{name}-linear-r11g11b10.bin", "<u4").reshape(1080, 1920)
    low = display(original(frame), exposure)
    high = display(hdr, exposure)
    low.save(out / f"{name}-input.png")
    high.save(out / f"{name}-nss.png")
    pair = Image.new("RGB", (3840, 1080))
    pair.paste(low.resize(high.size, Image.Resampling.NEAREST))
    pair.paste(high, (1920, 0))
    pair.save(out / f"{name}-pair.png")
    # Keep the same window in both halves. Show each output pixel twice.
    detail = Image.new("RGB", (544, 176))
    for col in (0, 1):
        x = 1232 + col * 1920
        detail.paste(pair.crop((x, 498, x+272, 674)), (272*col, 0))
    detail.resize((1088, 352), Image.Resampling.NEAREST).save(out / f"{name}-detail.png")
    print(name, "reset" if frame["reset"] else "history", out)
```

</details>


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
