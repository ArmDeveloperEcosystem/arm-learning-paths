---
title: "Run three frames and verify the output"
description: Run separate, combined and deferred submissions on Android, verify the HDR frame hashes and inspect the reconstructed images.
weight: 5
layout: learningpathall
---

## Select your device

After building the Android arm64 runner, run the application to verify all three reconstructed frames. Start by selecting your neural accelerator (NX)-capable device. 

Connect the NX-capable Android device to your Mac over USB and authorize Android Debug Bridge (`adb`). You'll run the shell runner directly on this device. 

Identify the device serial:

```bash
adb devices -l
```

Note the value from the first column of the device list as the serial value.

Replace `YOUR_DEVICE_SERIAL` with the serial value from the list and run the shell runner:

```bash
export SERIAL='YOUR_DEVICE_SERIAL'
adb -s "$SERIAL" get-state
adb -s "$SERIAL" shell getprop ro.product.cpu.abilist
adb -s "$SERIAL" shell df -h /data/local/tmp
adb -s "$SERIAL" shell cmd gpu vkjson |
  grep -E '"extensionName".*"VK_(ARM_(tensors|data_graph)|EXT_custom_border_color)"'
```

Expect `device`, `arm64-v8a` in the application binary interface (ABI) list, at least 200 MB free, and all three extension names. These commands provide an initial compatibility check. When the runner starts, it also checks the required Vulkan features, queue support, and tensor limits.

## Stage your build

Run the following command to stage your build:

```bash
BUNDLE="$PWD/artifacts/android"
REMOTE=$(adb -s "$SERIAL" shell mktemp -d /data/local/tmp/nss-lab.XXXXXX | tr -d '\r')
echo "$REMOTE"
```

Check that the printed directory begins with `/data/local/tmp/nss-lab.`. Keep that path for cleanup.

Define a function so that you can repeat the test with your own build:

```bash
stage_nss() {
  case "$REMOTE" in /data/local/tmp/nss-lab.??????) ;; *) return 1 ;; esac
  adb -s "$SERIAL" push "$BUNDLE/runtime" "$BUNDLE/assets" "$BUNDLE/SHA256SUMS" "$REMOTE/" &&
  adb -s "$SERIAL" shell "cd '$REMOTE' && sha256sum -c SHA256SUMS && chmod 755 runtime/nss_async_frame_benchmark"
}
stage_nss
```

Ensure that the device reports `OK` for all files, including `model.pte` and `capture.bin`. If the transfer stops, rerun `stage_nss` and check the hashes again.

## Compare submissions

Compare the submissions. Use the same model, resident inputs, and application allocations for all three runs. Change only how the commands reach the queue. The runner requires a fresh output directory each time:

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

The output is similar to:

```output
PASS separate | 3/3 HDR matches | 3 submissions/frame | 0 CPU boundary bytes
PASS combined | 3/3 HDR matches | 1 submission/frame | 0 CPU boundary bytes
PASS deferred | 3/3 HDR matches | 1 submission/frame | 0 CPU boundary bytes
```

On the reference Android device, all nine packed high dynamic range (HDR) images matched their reference hashes. The separate path used three submissions and three waits per frame. Combined and deferred execution each used one submission and one wait. Compare your checker output with the reference results.

The [checker](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/check.py) hashes the packed HDR files on your Mac and compares them with the [reference hashes](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/expected.sha256). It also reads `pipeline.json` to verify the device identity, registered buffers, waits, and host copies. The `executed_quality_unvalidated` status of the runner means that the external check is still needed.

Exact hashes establish agreement with this reference on the tested setup. A mismatch on another driver needs investigation. Keep the output and first check the model, shader hashes, frame order, and history reset. These three frames don't measure perceptual quality or sustained throughput.

## Compare the original render with the NSS output

The image on the left shows the original 960 × 540 color input enlarged with nearest-neighbor sampling. The image on the right shows the 1920 × 1080 NSS reconstruction:

![The same restaurant facade appears on both sides with the low-resolution input on the left and the NSS reconstruction on the right#center](frame-002-pair.webp "Frame 2 after two frames of history")

Both images use the same exposure, tone mapping, and sRGB conversion. These are display previews of linear HDR data. The left side is the render that the model receives. It isn't a high-resolution ground truth.

The full-frame previews are reduced for the page. Use the following lossless crop to inspect the thin green window bars and the small curls below the balcony rail:

![Matching crops show blocky curls under the railing on the left and more continuous curved edges on the right#center](frame-002-detail.png "Frame 2 at twice the output pixel size, input on the left and NSS on the right")

Look for stair steps, broken lines, and doubled edges. The curves change visibly between the two views. A smoother contour alone doesn't establish that the model recovered the correct detail.

<details>
<summary>Compare the reset frame and the first frame with history</summary>

![The first view of the restaurant compares the original input with NSS immediately after the history reset#center](frame-000-pair.webp "Frame 0 with empty history")

![The second view compares the original input with NSS using the previous frame for reconstruction#center](frame-001-pair.webp "Frame 1 with one frame of history")

</details>

The [Arm Neural Graphics Dataset](https://huggingface.co/datasets/Arm/neural-graphics-dataset) provides the scene. The previews combine tone-mapped, resized, or cropped inputs and reconstructed outputs. Use and distribution of the dataset and these previews are subject to the [Arm AI Model Community License](../arm-ai-model-community-license.pdf), including the acceptable use provisions in clause 4. The underlying [Amazon Lumberyard Bistro](http://developer.nvidia.com/orca/amazon-lumberyard-bistro) scene ([asset download](https://casual-effects.com/g3d/data10/research/model/bistro/Exterior.zip)) is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Copyright 2017 Amazon Lumberyard.

### Inspect your own frames

Use the staged capture and the packed HDR files pulled from Android. Run the [preview script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/preview.py) on the Mac:

```bash
.aot/bin/python preview.py "$BUNDLE/assets" first-deferred
open first-deferred/previews/frame-002-pair.png
open first-deferred/previews/frame-002-detail.png
```

This step runs after inference and adds no work to the benchmark.

The script writes four PNGs per frame in `first-deferred/previews`. Open `frame-002-input.png` and `frame-002-nss.png` at native resolution, or inspect the side-by-side pair at 100% zoom. Inspect the frames and look for shifted colors or trails along the railing. If both sides look too bright or dark, check the exposure override first. For an exact comparison, use the original `.bin` hashes.

## Diagnose startup failures

If you encounter startup failures, perform the following checks:

| Symptom | Check |
|---|---|
| Method load rejects device mode | Register the device before loading the method. Use `lookup_only` in the VGF delegate. |
| Required VGF features are unavailable | Confirm support for tensor and graph extensions. Preserve the Vulkan 1.3 and tensor feature queries when adding shader features. |
| Missing `vkDestroyInstance` | Check that the prepared API returns the Vulkan instance associated with the loaded graph. |
| The runner requests a new output directory | Choose a fresh result name on both the device and the Mac. |

## What you've accomplished and what's next

You've verified that the separate, combined, and deferred submission modes reproduce all three reference HDR frames. You've also inspected how temporal history changes the reconstruction. Keep the staged files for [measuring timing and frame latency](/learning-paths/mobile-graphics-and-gaming/nss-executorch-android/6-measure/).

Next, you'll confirm which buffers are shared at the model boundary. 
