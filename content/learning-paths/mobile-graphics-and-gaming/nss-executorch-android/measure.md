---
title: "Measure completed frame latency"
weight: 7
layout: learningpathall
---

## Compare continuous and paced replay

Keep the phone awake and use the same battery, thermal and display conditions for each run. Avoid other workloads. The runner uses Android's default CPU scheduling and affinity. It doesn't lock GPU clocks.

The three-frame correctness replay includes output readbacks. For timing, reuse those inputs on the GPU and save only the last image. Keep deferred submission and registered allocations fixed. Change the target cadence from continuous to 60 Hz.

```bash
time_nss() {
  local fps="$1"
  local result="$2"
  adb -s "$SERIAL" shell "cd '$REMOTE' && LD_LIBRARY_PATH=./runtime NX_SUSTAIN_SECONDS=30 NX_SUSTAIN_FPS=$fps ./runtime/nss_async_frame_benchmark assets/model.pte assets/smoke-sequence.json assets/shaders deferred $result resident registered" &&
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

## Interpret the measurements

Each sample includes preprocessing, inference, reconstruction and completion. Startup, input uploads, pacing sleeps and final readback fall outside the measured interval. In combined execution, the delegate can submit work for the entire frame. Its elapsed time alone cannot isolate neural graph execution.

A 60 Hz presentation interval is about 16.7 ms. Subtract the paced p95 from that interval to estimate how much time remains for other work in a serial pipeline. This replay omits scene rendering and presentation, and it resets history every three frames. Use a longer representative sequence before drawing conclusions about a game.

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
