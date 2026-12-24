---
title: Tune VIO for real-time replay on the RDK X5
description: Change the stereo input rate and feature count one at a time, then compare VIO frame time, CPU use, dropped frames, and trajectory error on the RDK X5.
weight: 7

layout: "learningpathall"
---

## Overview

On the previous page, you found that the VIO node needs about 115 milliseconds of processing for each frame on average, while the dataset delivers a new frame every 50 milliseconds. The node uses about 1.9 of the 8 Cortex-A55 cores, drops about half of the frames, and gives a different trajectory error in every real-time run. Most of its CPU time goes to the image-processing front end.

On this page, you change the workload so that it fits the CPU, without changes to the VIMS software. D-Robotics recommends a method for this: fix a baseline, then change one parameter at a time, and record the processing speed, the dropped frames, and the trajectory error for each change. You do this for two settings:

1. **The input frame rate.** You convert the dataset again with fewer frames per second, as a camera configured for a lower frame rate would deliver them. The IMU data stays at 200 samples per second.
2. **The number of features.** You change `num_pts`, the number of features that the front end extracts and tracks in each camera image.

For each setting, you run the node in offline bag mode, which gives the cost per frame and an error that you can reproduce, and in real-time replay, which shows whether the node keeps up.

Use one of your previous runs at **20 fps and 200 features per camera** as the baseline. You will test two changes to see whether VIO can process every frame in real time:

- Lower the replay rate from 20 fps to 6.7 fps.
- Keep the replay rate at 6.7 fps and reduce the tracked feature limit to 100 per camera.

## Download the 6.7 fps bag

On the **RDK X5**, download a prepared ROS bag offering a rate of 6.7 fps, and verify its checksum.

```bash
cd ~/lp2-tumvi
release_url="https://github.com/arm-education/visual-inertial-odometry-on-rdk-x5/releases/download/v1.0.0"
archive=rdkx5-vio-room1-6.7fps-v1.0.0.tar.gz
curl -fLO "$release_url/$archive"
curl -fLO "$release_url/$archive.sha256"
sha256sum -c "$archive.sha256" && tar -xzf "$archive"
```

Check the stereo image and IMU message counts in the extracted bag.

```bash
source "$HOME/vims-replay/setup.bash"
ros2 bag info "$HOME/lp2-tumvi/room1_512_vertical_s3"
```

```output
Duration:          141.050428000s
...
Messages:          29063
Topic information: Topic: /sub_image_combine_raw | Type: sensor_msgs/msg/Image | Count: 941 | Serialization Format: cdr
                   Topic: /drobotics_imu/bmi08x_imu | Type: sensor_msgs/msg/Imu | Count: 28122 | Serialization Format: cdr
```

The `room1_512_vertical_s3` bag contains 941 stereo pairs and 28,122 IMU samples.

## Measure the effect of a lower frame rate

Select the `performance` governor again to match the setup for the baseline recordings.

```bash
echo performance | sudo tee /sys/devices/system/cpu/cpufreq/policy0/scaling_governor
```

Rerun the measurement script once. Allow about three minutes for the run to complete.

```bash
BAG="$HOME/lp2-tumvi/room1_512_vertical_s3" \
  CFG="$HOME/lp2-tumvi/config/tumvi_512/estimator_config.yaml" \
  ~/vio_measure.sh ~/vio_runs/rt_s3_np200
```

## Measure the effect of tracking fewer features

On the **RDK X5**, copy the configuration and set `num_pts` to 100. Copy the whole folder so the new configuration can still find the camera and IMU calibration files.

```bash
cd ~/lp2-tumvi/config
mkdir -p np100
cp -r tumvi_512/. np100/
sed -i 's/^num_pts: 200 /num_pts: 100 /' np100/estimator_config.yaml
grep -H '^num_pts:' tumvi_512/estimator_config.yaml np100/estimator_config.yaml
```

Check that the original still shows 200 and the copy shows 100. Run the measurement again using the same 6.7 fps bag.

```bash
BAG="$HOME/lp2-tumvi/room1_512_vertical_s3" \
  CFG="$HOME/lp2-tumvi/config/np100/estimator_config.yaml" \
  ~/vio_measure.sh ~/vio_runs/rt_s3_np100
```

## Check dropped frames and trajectory error

Record CPU use and mean frame time from the script output. Count `drop image` lines in each run's `vio.log` to see whether the node kept up. The commands here use `r1` from page 5 as the baseline.

```bash
for run in r1 rt_s3_np200 rt_s3_np100; do
  printf "%s: " "$run"
  grep -c "drop image" "$HOME/vio_runs/$run/vio.log"
done
```

On the **RDK X5**, restore the governor you saved on page 5.

```bash
cat ~/vio_governor.txt | sudo tee /sys/devices/system/cpu/cpufreq/policy0/scaling_governor
```

On your **workstation**, copy the three pose bags to new folders. Replace `<x5-user>` and `<x5-address>` with your RDK X5 username and IP address. If you use different destination names, use those names in the evaluation command.

```bash
scp -r "<x5-user>@<x5-address>:vio_runs/r1/vio_out" "$HOME/tumvi/rt20_np200"
scp -r "<x5-user>@<x5-address>:vio_runs/rt_s3_np200/vio_out" "$HOME/tumvi/rt_s3_np200"
scp -r "<x5-user>@<x5-address>:vio_runs/rt_s3_np100/vio_out" "$HOME/tumvi/rt_s3_np100"
```

The last command counts the frames that the node dropped from its image queue. Each dropped frame logs a line such as `drop image: ..., que size: 3`. Compute the error of the recorded `vio_out` bag on your workstation as before.

The `frame time` line is the sampled value. To get the average over all frames, which the tables below use, run the command from the profiling page on `~/vio_runs/rt_s3_np100/vio.log`. For this run, it gives 68.8 ms.

When you finish all runs, restore the governor as described on the profiling page.

## Results: input frame rate

The table shows the TUM-VI configuration with 200 features at four input frame rates. The 20 Hz row is the baseline from the earlier pages:

| Input frame rate (frame interval) | Offline: time per frame | Offline: ATE | Real-time: dropped frames | Real-time: VIO CPU | Real-time: ATE |
| --- | --- | --- | --- | --- | --- |
| 20 Hz (50 ms) | about 90 ms | 0.274 m | about 1,530 of 2,821 | 190% | 0.35 to 0.57 m |
| 10 Hz (100 ms) | about 120 ms | 0.301 m | 256 of 1,411 | 185% | 0.446 m |
| 6.7 Hz (150 ms) | about 138 ms | 0.736 m | 3 of 941 | 178% | 0.732 m |
| 5 Hz (200 ms) | not initialized | none | not initialized | 51% | none |

At 6.7 Hz, the processing time per frame is shorter than the frame interval, so the node keeps up. It dropped only 3 frames, and its real-time error matches the offline error. At 10 and 20 Hz, it can't keep up and drops frames.

The time per frame grows as the frame rate falls, from about 90 to about 138 milliseconds. A likely reason, which this Learning Path doesn't verify, is that the camera moves further between two frames, so the front end must track features over a longer distance and detect more new ones. As a result, the node still uses about 1.8 cores at 6.7 Hz. Lowering the frame rate made the node keep up, but it didn't free much CPU.

{{% notice Note %}}
At 5 Hz, the node never initializes on this sequence, in either mode. It also logs `Detect Image lost, ts diff: 0.20` for every frame. According to D-Robotics, this warning appears when the gap between two images is more than 0.19 seconds, and it doesn't drop frames or stop the initialization. So the warning doesn't explain the failure, and this Learning Path didn't find the cause.
{{% /notice %}}

The result agrees with the VIMS parameter reference, which uses 6 frames per second on the RDK X5 at a resolution of 640x352 pixels per camera. TUM-VI has 512x512 pixels per camera, a similar number of pixels. The conditions aren't the same, so treat this as agreement, not as a measurement of the VIMS default.

## Results: number of features

The table shows the 6.7 Hz bag, the only frame rate at which the baseline keeps up, with five values of `num_pts`. The row for 200 is from the previous table:

| `num_pts` | Offline: time per frame | Offline: ATE | Real-time: time per frame (all-frames mean) | Real-time: VIO CPU | Real-time: dropped frames | Real-time: ATE |
| --- | --- | --- | --- | --- | --- | --- |
| 100 | about 75 ms | 0.304 m | 69 ms | 94% | 0 | 0.304 m |
| 150 | about 111 ms | 0.436 m | 106 ms | 140% | 0 | 0.437 m |
| 200 | about 138 ms | 0.736 m | 136 ms | 178% | 3 | 0.732 m |
| 250 | about 167 ms | 0.828 m | 166 ms | 187% | 100 | 0.637 m |
| 300 | about 190 ms | 0.903 m | 192 ms | 186% | 195 | 1.080 m |

The processing time per frame grows almost in proportion to the number of features. This matches the profile on the previous page, where the feature tracking front end used most of the CPU time.

With 100 or 150 features, each frame takes less than the 150-millisecond interval. The node drops no frames, and its real-time error is the same as its offline error. With 250 or 300 features, it can't keep up, and the real-time error depends on which frames it drops.

With 100 features at 6.7 Hz, the VIO node uses less than one of the eight Cortex-A55 cores. That is about half the CPU of the 200-feature setting, and it leaves the other cores for other work. This Learning Path doesn't measure how much of that the rest of VIMS needs. For this sequence, images at 6.7 Hz, the IMU at 200 Hz, and 100 features are the verified lightweight configuration.

## Compare the results

Compare your runs in order. The first comparison shows the effect of giving VIO more time between stereo pairs. The second shows the effect of reducing the work VIO does per pair.

| Input rate | Features per camera | VIO CPU | Dropped stereo pairs | Position RMSE |
| --- | --- | --- | --- | --- |
| 20 fps | 200 | 190% | About 1,530 of 2,821 | 0.35 to 0.57 m |
| 6.7 fps | 200 | 178% | 3 of 941 | 0.732 m |
| 6.7 fps | 100 | 94% | 0 of 941 | 0.304 m |

Lowering the input rate cut the number of dropped pairs while VIO still used about 1.8 cores. At the same 6.7 fps, tracking 100 features cut the mean frame time from 143 ms to 77 ms.

## Summary

You ran a stereo VIO workload on the RDK X5 and measured its performance on the Arm CPU. At 20 fps, frames arrived faster than the node could process, causing some frames to be dropped. Profiling showed that stereo feature tracking was the largest CPU cost.

At 6.7 fps, with the node configured for 100 features per camera, the reference run logged 0 dropped frames and averaged less than one full core’s worth of CPU use.

