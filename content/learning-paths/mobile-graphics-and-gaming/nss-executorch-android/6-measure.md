---
title: "Measure completed frame latency"
weight: 7
layout: learningpathall
---

## Compare continuous and paced replay

Keep the phone awake and use the same battery, thermal and display conditions for each run. Avoid other workloads. The runner uses Android's default CPU scheduling and affinity. It doesn't lock GPU clocks.

The three-frame correctness replay includes output readbacks. For timing, reuse the inputs on the GPU and save only the last image. Keep deferred submission and registered allocations fixed. Change the target cadence from continuous to 60 Hz.

## Choose a replay length

For a quick check, use the three frames already on the device. To compare with the sample results below, use 100 consecutive frames. The longer sequence resets temporal history once every 100 frames and requires about 726 MB of additional device storage plus memory for the resident inputs.

To use the longer sequence, run this optional block from the lab root. It creates a separate capture and verifies the transferred bytes. Run it once and keep the same terminal open.

```bash
T=artifacts/timing-100
.aot/bin/python tools/prepare_nss_accuracy_sequence.py --frames 100 --output "$T"
(cd "$T" && shasum -a 256 capture.bin sequence.json > SHA256SUMS)
adb -s "$SERIAL" push "$T" "$REMOTE/" &&
  adb -s "$SERIAL" shell "cd '$REMOTE/timing-100' && sha256sum -c SHA256SUMS" &&
  NSS_SEQUENCE=timing-100/sequence.json
```

Check for two `OK` lines. The reference capture's SHA-256 digest was `a82d98d9f4568cf74b82b5643c5ad42305f54e42a67377f42107d7bde1f30133`.

## Run two pairs of measurements

Confirm the sequence path before you start. If you skipped the longer capture, the function uses the three-frame sequence.

```bash
NSS_SEQUENCE=${NSS_SEQUENCE:-assets/smoke-sequence.json}
echo "$NSS_SEQUENCE"
time_nss() {
  local fps="$1"
  local result="$2"
  adb -s "$SERIAL" shell "cd '$REMOTE' && LD_LIBRARY_PATH=./runtime NX_SUSTAIN_SECONDS=30 NX_SUSTAIN_FPS=$fps ./runtime/nss_async_frame_benchmark assets/model.pte $NSS_SEQUENCE assets/shaders deferred $result resident registered" &&
  adb -s "$SERIAL" pull "$REMOTE/$result" "$result" &&
  python3.12 measure.py "$result"
}
time_nss 0 continuous-1
time_nss 60 paced-1
```

The script prints the measured frame count, median (p50) and 95th percentile (p95) in milliseconds. It discards the first ten seconds. It also compares active time with a clock that includes Android suspend. If they differ by more than 250 ms, keep the device awake and repeat the run with a new result name.

Repeat the pair in reverse order with fresh names. Compare the same cadence across repetitions before interpreting differences between cadences.

```bash
time_nss 60 paced-2
time_nss 0 continuous-2
python3.12 measure.py continuous-1 continuous-2 paced-1 paced-2
```

## Compare with a sample Android run

On one arm64 Android device with an Arm Mali GPU, the 100-frame INT8 replay took **4.62–5.27 ms per frame at the median** when run continuously. At a target cadence of 60 Hz, the median rose to **12.69–14.80 ms**. The runtime used three application buffers registered at Method load, deferred completion and one queue submission per frame.

These results come from a previously built PTE with the same VGF graph and shaders as the fresh export. Each row summarizes one run of at least 30 seconds. We applied the lesson's `measure.py` to the saved frame records, including all frames after the first ten seconds. We excluded the first pair because Android suspended during the continuous run.

| Replay | Measured frames | p50 (ms) | p95 (ms) |
|---|---:|---:|---:|
| Continuous, first retained run | 3,707 | 5.272 | 6.537 |
| Continuous, second retained run | 4,068 | 4.618 | 6.097 |
| 60 Hz, first retained run | 1,300 | 14.799 | 16.476 |
| 60 Hz, second retained run | 1,300 | 12.691 | 16.231 |

The phone ran on battery with the display off and GPU clocks under system control. Pacing changed the time between submissions. The measurements alone can't establish why processing took longer at 60 Hz. Compare runs at the same cadence and sequence length on your device.

## Interpret the measurements

Each sample includes preprocessing, inference, reconstruction and completion. Startup, input uploads, pacing sleeps and final readback fall outside the measured interval. In combined execution, the delegate can submit work for the entire frame. Its elapsed time alone cannot isolate neural graph execution.

A 60 Hz presentation interval is about 16.67 ms. In the first retained paced run, a p95 of 16.476 ms left about 0.19 ms for other work in a serial pipeline. The replay omits scene rendering and presentation. A continuous median near 5 ms therefore doesn't establish that a game can sustain 60 frames per second.

Check the `frame_submission_count` fields from the correctness exercise. Moving from three submissions to one reduces the number of submissions by two thirds. That count alone doesn't establish a latency improvement. To isolate the effect of submission mode, hold the cadence constant and repeat with `separate` in place of `deferred`.

## Clean up the replay

After pulling your results, delete only the temporary directory created for this lab.

```bash
case "$REMOTE" in
  /data/local/tmp/nss-lab.??????) adb -s "$SERIAL" shell "rm -r '$REMOTE'" ;;
  *) echo "Check the staging directory before cleanup" ;;
esac
```

You can now trace the checkpoint through AoT export and Android execution, verify the shared allocations and frame hashes, and use completed-frame measurements to evaluate changes to your pipeline.

## Inspect the timing calculation

The script filters the warm-up interval and calculates percentiles from completed frames. Compare the two clocks before interpreting a run.

<details>
<summary><code>measure.py</code></summary>

```python
"""Report completed frame times from a sustained resident replay."""
import json
from pathlib import Path
import statistics
import sys

for folder in map(Path, sys.argv[1:]):
    report = json.loads((folder / "pipeline.json").read_text())
    frames = report["frames"]
    if not report["shared_device_verified"] or report["boundary_host_copy_bytes_per_frame"]:
        raise SystemExit(f"{folder}: check the GPU sharing configuration")
    active = report["loop_elapsed_ms"] / 1000
    elapsed = (frames[-1]["frame_boot_end_ns"] - frames[0]["frame_boot_start_ns"]) / 1e9
    if active < 30 or abs(active - elapsed) > 0.25:
        raise SystemExit(f"{folder}: repeat this run, active={active:.2f}s elapsed={elapsed:.2f}s")
    values = [f["processing_ms"] for f in frames if f["loop_elapsed_ms"] >= 10000]
    if len(values) < 2:
        raise SystemExit(f"{folder}: insufficient samples")
    p95 = statistics.quantiles(values, n=100, method="inclusive")[94]
    print(f"{folder}  frames={len(values)}  p50={statistics.median(values):.3f} ms  p95={p95:.3f} ms")
```

</details>
