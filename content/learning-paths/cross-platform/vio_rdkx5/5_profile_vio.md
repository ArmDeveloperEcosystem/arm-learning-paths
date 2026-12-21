---
title: Measure and profile VIO on the RDK X5
description: Measure a real-time VIO replay baseline and use perf to identify feature tracking as the CPU bottleneck on the RDK X5.
weight: 6

layout: "learningpathall"
---

## Overview

In this section, you will measure the performance cost of the VIO node on the Arm Cortex-A CPU, and identify which operation consumes the most CPU time.
Before you begin, use the same CPU governor for the baseline and tuning runs so you can compare how changes to the VIO workload affect performance. 

On the **RDK X5**, save the current CPU governor to `vio_governor.txt` so you can restore it after profiling. Then, select the `performance` governor, which requests the highests allowed CPU frequency.

```bash
cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor | tee ~/vio_governor.txt
echo performance | sudo tee /sys/devices/system/cpu/cpufreq/policy0/scaling_governor
```

## Measure the VIO node

On the **RDK X5**, press `Ctrl+C` in each terminal still running the VIO node, `ros2 bag play`, or `foxglove_bridge`. If you already cleaned up at the end of page 4 and playback finished, you can skip this step.

The measurement script starts a fresh replay. It waits 20 seconds after playback starts, then samples CPU and memory use for 100 seconds. It records poses in `vio_out` and writes the node's log to `vio.log` in the run directory.

Create the script file on the **RDK X5**.

```bash
touch ~/vio_measure.sh
```

Open `~/vio_measure.sh` in a text editor, replace its contents with the script below, and save it.

```bash
#!/usr/bin/env bash
# Usage: [BAG=<bag>] [CFG=<estimator_config.yaml>] vio_measure.sh <out_dir>
# Background jobs of a non-interactive shell ignore SIGINT, so each ROS process is bounded with timeout.
OUT=$1; mkdir -p "$OUT"
BAG=${BAG:-$HOME/lp2-tumvi/room1_512_vertical}
CFG=${CFG:-$HOME/lp2-tumvi/config/tumvi_512/estimator_config.yaml}
source "$HOME/vims-replay/setup.bash" >/dev/null || exit 1
timeout -s INT -k 10s 175 ros2 launch drobotics_vio subscribe.launch.py config_path:=$CFG \
  auto_gen_config:=False downsample_cameras_already:=False base_to_imu_tf_required:=False \
  use_sim_time:=True > "$OUT/vio.log" 2>&1 &
sleep 8
timeout -s INT -k 10s 165 ros2 bag record -s sqlite3 -o "$OUT/vio_out" /drobotics_vio/poseimu > "$OUT/record.log" 2>&1 &
sleep 2
timeout -s INT -k 10s 160 ros2 bag play "$BAG" --clock > "$OUT/play.log" 2>&1 &
sleep 20
VIO=$(sed -nE 's/.*\[drobotics_vio_node-[0-9]+\]: process started with pid \[([0-9]+)\].*/\1/p' "$OUT/vio.log")
if ! [[ "$VIO" =~ ^[0-9]+$ ]]; then
  printf 'Could not read the VIO PID from %s\n' "$OUT/vio.log" >&2
  exit 1
fi
for i in $(seq 1 100); do echo "$i $(awk '/^Pss:/{print $2}' /proc/$VIO/smaps_rollup)"; sleep 1; done > "$OUT/pss.txt" &
for i in $(seq 1 20); do timeout 3 hrut_somstatus 2>/dev/null | awk '/bpu0:/{print $NF}'; sleep 2; done > "$OUT/bpu.txt" &
LC_ALL=C pidstat -h -H -u -r -p "$VIO" 1 100 > "$OUT/pidstat.txt"
wait
echo "== $(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor), $(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq) kHz"
awk '$1 ~ /^[0-9]+$/ && NF>=15 {c+=$8; r+=$13; n++}
     END {if (n) printf "VIO CPU=%.1f%% RSS=%.1f MiB\n", c/n, r/n/1024; else exit 1}' "$OUT/pidstat.txt"
awk '{s+=$2; n++} END {printf "VIO PSS=%.1f MiB\n", s/n/1024}' "$OUT/pss.txt"
awk '{s+=$1; n++} END {printf "BPU=%.1f%%\n", s/n}' "$OUT/bpu.txt"
grep -oE '\[TIME\]: [0-9.]+ms total' "$OUT/vio.log" | grep -oE '[0-9.]+' | tail -n +20 | sort -n |
  awk '{a[NR]=$1; s+=$1} END {printf "frame time: mean=%.1f ms p50=%.1f ms p95=%.1f ms\n", s/NR, a[int(NR*0.5)], a[int(NR*0.95)]}'
```
Make the script executable:

The `pidstat` columns used are `%CPU` (field 9) and `RSS` in KB (field 14). 100% CPU is one full core, so the RDK X5 has 800% in total. The frame time is the `total` value of the `[TIME]` lines that the node logs about twice per second, each for its latest frame, without the first 20 lines. It is a sample of the frames, not every frame, and its mean is higher than the average over all frames, as the results below show.

The command below runs the script three times. Allow about 10 minutes for the run to be complete.

```bash
for r in 1 2 3; do ~/vio_measure.sh ~/vio_runs/r$r; done
```

Each run should report an output of this form:

```output
== performance, 1500000 kHz
VIO CPU=188.7% RSS=85.0 MiB
VIO PSS=72.2 MiB
BPU=0.0%
frame time: mean=133.8 ms p50=143.6 ms p95=183.0 ms
...
```

`hrut_somstatus` also tries to read some files that only `root` can read, so the script discards its error messages.

To get the pose output rate of the whole replay, count the recorded poses on your workstation, or run `ros2 bag info ~/vio_runs/r1/vio_out` on the RDK X5 and divide the pose count by the duration.

Each `[TIME]` line also reports the running average over all frames so far, `avg(excl zupt)`, and the number of frames, `img count`. To get the average over all frames after the first 20 lines, run this on the **RDK X5**:

```bash
grep '\[TIME\]' ~/vio_runs/r1/vio.log | tail -n +20 | \
  sed -E 's/.*avg\(excl zupt\): ([0-9.]+)ms.*img count: ([0-9]+),.*/\1 \2/' | \
  awk 'NR==1{a=$1;n=$2} END{printf "frames=%d mean=%.1f ms\n", $2-n, ($1*$2-a*n)/($2-n)}'
```

The output is similar to:

```output
frames=1112 mean=114.8 ms
```

## Results

The table shows three real-time runs with the CPU fixed at 1.5 GHz. CPU and memory are from the 100-second window after the 20-second warm-up. Frame time and pose rate cover the whole replay:

| Run | VIO CPU | VIO RSS | VIO PSS | Sampled frame time (mean / p50 / p95) | Pose rate, whole replay |
| --- | --- | --- | --- | --- | --- |
| 1 | 188.7% | 85.0 MB | 72.2 MB | 133.8 / 143.6 / 183.0 ms | 9.25 Hz |
| 2 | 188.4% | 85.3 MB | 72.8 MB | 135.1 / 144.6 / 180.5 ms | 9.26 Hz |
| 3 | 188.8% | 84.9 MB | 72.3 MB | 137.5 / 146.8 / 183.9 ms | 9.11 Hz |

The VIO log, however, shows that the node takes about 135 ms per processed frame. With a new stereo pair arriving every 50 ms, it is evident that the node falls behind and drops images from its queue.

In an earlier set of six runs with the same configuration, which alternated the `performance` and default `schedutil` governors, both governors gave the same results: 189.7 to 190.3% CPU and 9.09 to 9.27 Hz. With both governors, the frequency read 1.5 GHz at the end of each run. It wasn't sampled during the runs.

The same six runs show two things that the table hides:

- **The average over all frames is about 115 ms** (113 to 116 ms), lower than the sampled mean of 130 to 138 ms in those runs. Frames that take longer are probably more likely to be the one that the node logs, but this Learning Path doesn't verify the cause. At about 8.4 frames per second, 115 ms adds up to about one second of processing per second, which fits a node that handles one frame at a time and is always busy.
- **The pose rate isn't constant.** It's about 17 Hz in the first 12 seconds, and 8.3 to 8.4 Hz between 20 and 120 seconds. The whole-replay rate of about 9 Hz is the average of both.

The frame time is processing time. It doesn't include the time that a frame waits in the queue, so it isn't the end-to-end latency.

For comparison, in offline bag mode the node processed all 2,821 frames in about 254 seconds, about 11 frames per second. In three runs, measured over a 30-second window, it used 147.2 to 147.4% CPU and 81 to 83 MB RSS.

Find `process started with pid [N]` for `drobotics_vio_node` in the launch terminal. In another **RDK X5** terminal, run the following command and enter the number inside the brackets.

```bash
read -r -p "VIO process ID: " VIO
```

After about 25 seconds of playback, record 30 seconds of user-space CPU cycles in that same terminal while playback is still running.

```bash
perf record -F 999 -g -e cycles:u -p "$VIO" -o ~/vio_perf.data -- sleep 30
```

Group the samples by library to see where the node spends its CPU time.

```bash
perf report -i ~/vio_perf.data --no-children --sort dso -g none --stdio | grep -E "^\s+[0-9]" | head -8
```

The example shows a 30-second profile from the Fast DDS setup on page 2. 

```output
    23.47%  libopencv_imgproc.so.4.5.4d
    23.39%  libopencv_video.so.4.5.4d
    22.81%  libopencv_core.so.4.5.4d
     8.79%  libdrobotics_vio_lib.so
     7.83%  libopencv_calib3d.so.4.5.4d
     7.12%  libc.so.6
     1.78%  libfastrtps.so.2.6.10
     0.82%  libdrobotics_vio_lib_component.so
```

OpenCV accounts for about three quarters of the sampled cycles. The library report includes those cycles even where missing OpenCV symbols leave individual functions listed by address.

Group the samples by library and function to see which stages account for the most cycles. The first percentage includes cycles in called functions. The second counts cycles in the function itself. Missing frame pointers can cause `--children` to undercount the first percentage.

```bash
perf report -i ~/vio_perf.data --children --sort dso,sym -g none --stdio | \
  grep -E "ov_msckf::(VioManager|Updater|StateHelper|Propagator)|ov_core::TrackKLT" | head -8 | cut -c1-130
```

Look for the `TrackKLT` entries and the estimator update in the output.

```output
    53.33%     0.00%  libdrobotics_vio_lib.so                                    [.] ov_msckf::VioManager::track_image_and_update
    44.15%     0.00%  libdrobotics_vio_lib.so                                    [.] std::_Function_handler<void (cv::Range const&
    41.97%     0.01%  libdrobotics_vio_lib.so                                    [.] ov_core::TrackKLT::feed_new_camera
    19.53%     0.01%  libdrobotics_vio_lib.so                                    [.] ov_core::TrackKLT::feed_stereo
    16.36%     0.06%  libdrobotics_vio_lib.so                                    [.] ov_core::TrackKLT::perform_detection_stereo
     8.55%     0.11%  libdrobotics_vio_lib.so                                    [.] ov_msckf::VioManager::do_feature_propagate_up
     4.02%     0.04%  libdrobotics_vio_lib.so                                    [.] ov_msckf::UpdaterMSCKF::update
     2.61%     0.16%  libdrobotics_vio_lib.so                                    [.] ov_msckf::StateHelper::EKFUpdate
```

The `TrackKLT` front end finds and tracks features in the stereo images. Its `feed_new_camera` entry accounts for about 42% of the sampled cycles including calls. The estimator uses those features and the IMU readings to update the pose, and its `do_feature_propagate_update` entry accounts for about 9%. The reports point to feature tracking as the bottleneck in this replay.

The VIMS VIO node is based on OpenVINS, an open-source filter-based VIO. Its work for each frame has two parts:

- **The front end** finds features in the left and right images and tracks them from frame to frame with the Kanade-Lucas-Tomasi (KLT) method. This is the `TrackKLT` code, and most of its work happens in OpenCV image functions such as optical flow, corner refinement (`cornerSubPix`), and feature detection.
- **The back end** propagates the state with the IMU measurements and updates it with the tracked features in a multi-state constraint Kalman filter (MSCKF). This is the `do_feature_propagate_update` and `UpdaterMSCKF` code, mostly matrix operations with Eigen.

The profile shows that the front end dominates. About three quarters of the cycles are in OpenCV, and the filter update takes about a tenth (8.6 to 10.4% in four profiles). The node uses about 1.9 cores, and with this load it needs about 115 milliseconds for a frame on average, while frames arrive every 50 milliseconds.

The measurements also tell you what doesn't change the result here:

- The CPU governor made no measurable difference in this workload. The frequency read 1.5 GHz at the end of each run with both governors, which suggests that the cores ran at their maximum, but it wasn't sampled during the runs. With other workloads the governor can matter, so keep it fixed when you measure.
- The BPU doesn't take part in VIO, so it can't speed up this node without changes to the software.

To process every frame in real time, the node needs less work per frame or fewer frames, for example fewer features, a lower input frame rate, or smaller images. Those changes affect accuracy. Keep this measurement as the baseline: on the next page, you change one parameter at a time and record the processing speed, the dropped frames, and the trajectory error for each change.

## Limits of this profile

- The system OpenCV libraries don't include symbols, so `perf report` shows some OpenCV functions only as addresses. The library-level shares are still correct.
- `perf` here records user-space cycles (`cycles:u`) only. Time in the kernel, for example in the camera driver, and work on hardware accelerators such as the BPU aren't included.
- The call graphs use frame pointers, and some libraries don't keep them. The `--children` percentages are lower bounds.
- Arm Performix Code Hotspots isn't available on this RDK X5 image, because the kernel doesn't include the tracing file system that it needs. This is the same limit as on the RDK OS image without VIMS.
- All numbers are for the TUM-VI `room1` sequence at 512x512 pixels and 20 frames per second. With a different camera, resolution, or frame rate, the cost per frame and the share of the front end change. Don't compare them with resource figures in the VIMS documentation, which were measured under other conditions.

## Restore the CPU governor

Restore the CPU governor you saved before the measurements.

```bash
cat ~/vio_governor.txt | sudo tee /sys/devices/system/cpu/cpufreq/policy0/scaling_governor
```

## What you have accomplished

You measured CPU use, memory use, and frame time during real-time replay and used `perf` to identify stereo feature tracking as the main CPU cost. On the next page, you use these measurements as a baseline for testing a lower frame rate and fewer features.
