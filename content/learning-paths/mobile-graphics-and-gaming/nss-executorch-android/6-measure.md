---
title: "Measure completed frame latency"
description: Measure continuous and 60 Hz NSS replay on Android, detect suspended runs, and interpret completed-frame latency.
weight: 7
layout: learningpathall
---

## Compare continuous and paced replay

To measure completed frame latency, keep the phone awake. Use the same battery, thermal, and display conditions for each run. Avoid other workloads. The runner uses default Android CPU scheduling and affinity. It doesn't lock GPU clocks.

The three-frame correctness replay includes output readbacks. For timing, reuse the inputs on the GPU and save only the last image. Keep deferred submission and registered allocations fixed. Change the target cadence from continuous to 60 Hz.

### Choose a replay length

For a quick check, use the three frames already on the device. Skip to [Run two pairs of measurements](/learning-paths/mobile-graphics-and-gaming/nss-executorch-android/6-measure/#run-two-pairs-of-measurements).

If you want to compare with the reference results, use 100 consecutive frames. The longer sequence resets temporal history once every 100 frames. It requires about 726 MB of additional device storage plus memory for the resident inputs.

To use the longer sequence, run the following block from `examples/nss-android`. It creates a separate capture and verifies the transferred bytes. Run it once and keep the same terminal open:

```bash
T=artifacts/timing-100
.aot/bin/python tools/prepare_nss_accuracy_sequence.py --frames 100 --output "$T"
(cd "$T" && shasum -a 256 capture.bin sequence.json > SHA256SUMS)
adb -s "$SERIAL" push "$T" "$REMOTE/" &&
  adb -s "$SERIAL" shell "cd '$REMOTE/timing-100' && sha256sum -c SHA256SUMS" &&
  NSS_SEQUENCE=timing-100/sequence.json
```

Check for two `OK` lines. The SHA-256 digest of the reference capture was `a82d98d9f4568cf74b82b5643c5ad42305f54e42a67377f42107d7bde1f30133`.

### Run two pairs of measurements

Confirm the sequence path before you start. If you skipped the longer capture, the function uses the three-frame sequence:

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

The [timing script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/measure.py) prints the measured frame count, median (p50), and 95th percentile (p95) in milliseconds. It discards the first ten seconds. The script also compares active time with a clock that includes Android suspend. If they differ by more than 250 ms, keep the device awake and repeat the run with a new result name.

Compare the two clocks before interpreting a run.

Repeat the pair in reverse order with fresh names:

```bash
time_nss 60 paced-2
time_nss 0 continuous-2
python3.12 measure.py continuous-1 continuous-2 paced-1 paced-2
```

Compare the same cadence across repetitions before interpreting differences between cadences.

## Compare with a sample Android run

The sample run was captured on an arm64 Android device with Arm Mali G2-Ultra NX. The 100-frame INT8 replay took 4.62 to 5.27 ms per frame at the median when run continuously. At a target cadence of 60 Hz, the median rose to 12.69 to 14.80 ms. The runtime used three application buffers registered at method load, deferred completion, and one queue submission per frame.

The following results come from a previously built `.pte` file with the same Vulkan Graph Format (VGF) graph and shaders as the fresh export:

| Replay | Measured frames | p50 (ms) | p95 (ms) |
|---|---:|---:|---:|
| Continuous, first retained run | 3,707 | 5.272 | 6.537 |
| Continuous, second retained run | 4,068 | 4.618 | 6.097 |
| 60 Hz, first retained run | 1,300 | 14.799 | 16.476 |
| 60 Hz, second retained run | 1,300 | 12.691 | 16.231 |

Each row summarizes one run of at least 30 seconds. The analysis used `measure.py` on the saved frame records, including all frames after the first ten seconds. The analysis excluded the first pair because Android suspended during the continuous run.

The phone ran on battery with the display off and GPU clocks under system control. Pacing changed the time between submissions. The measurements alone can't establish why processing took longer at 60 Hz. Compare runs at the same cadence and sequence length on your device.

### Interpret the measurements

Each sample includes preprocessing, inference, reconstruction, and completion. Startup, input uploads, pacing sleeps, and final readback aren't part of the measured interval. In combined execution, the delegate can submit work for the entire frame. Its elapsed time alone can't isolate neural graph execution.

A 60 Hz presentation interval is about 16.67 ms. In the first retained paced run, a p95 of 16.476 ms left about 0.19 ms for other work in a serial pipeline. The replay omits scene rendering and presentation. A continuous median near 5 ms therefore doesn't establish that a game can sustain 60 frames per second.

Check the `frame_submission_count` fields. Moving from three submissions to one reduces the number of submissions by two thirds. That count alone doesn't establish a latency improvement. To isolate the effect of submission mode, hold the cadence constant and repeat with `separate` in place of `deferred`.

## Clean up the replay

After recording your results, delete only the temporary directory that you created for the Learning Path:

```bash
case "$REMOTE" in
  /data/local/tmp/nss-lab.??????) adb -s "$SERIAL" shell "rm -r '$REMOTE'" ;;
  *) echo "Check the staging directory before cleanup" ;;
esac
```

## What you've accomplished

You can now trace the checkpoint through ahead-of-time (AoT) export and Android execution. You can verify the shared allocations and frame hashes and use completed-frame measurements to evaluate changes to your pipeline.
