---
title: Run visual-inertial odometry from a replayed dataset
description: Run the VIMS visual-inertial odometry node on the RDK X5 with a replayed TUM-VI sequence, record its trajectory, and compare the trajectory with the dataset ground truth.
weight: 5

layout: "learningpathall"
---

## Overview

On this page, you will run the VIMS visual-inertial odometry (VIO) node with the prepared ROS 2 bag as its input. You record the estimated trajectory, view it on your workstation, and compare it with the ground truth that comes with the dataset.

You will run the VIO node in two ways:

1. **Offline bag mode:** The VIO node reads the bag itself and processes every frame. Use this run to compare the estimated trajectory with the ground truth.
2. **Real-time replay:** Use `ros2 bag play` to publish the bag at its recorded rate, as a camera would. Watch the trajectory and tracked features in Foxglove.

Before you continue, return to the **RDK X5** terminal. If you opened a new RDK X5 terminal, source the environment prepared from the setup page:

```bash
source "$HOME/vims-replay/setup.bash"
```

Do this for every new **RDK X5** terminal opened.

## Run the VIO node in offline bag mode

Start recording the VIO poses.

```bash
mkdir -p ~/lp2-vio
ros2 bag record -s sqlite3 -o ~/lp2-vio/offline /drobotics_vio/poseimu
```

In a second terminal on the **RDK X5**, start the VIO node in offline bag mode.

```bash
ros2 launch drobotics_vio subscribe.launch.py \
  config_path:=$HOME/lp2-tumvi/config/tumvi_512/estimator_config.yaml \
  auto_gen_config:=False downsample_cameras_already:=False \
  base_to_imu_tf_required:=False use_sim_time:=True \
  offline_bag_path:=$HOME/lp2-tumvi/room1_512_vertical
```

With `auto_gen_config:=False`, VIMS uses the calibration you prepared. The other overrides match the recorded image resolution and let the node run without a robot base transform. `use_sim_time:=True` is required for the recorded IMU timestamps.

The node processes the 141-second sequence in about four minutes. Expect some inactivity within that time. At the end, check the replay summary for these counts.

```output
[drobotics_vio_node-1]   imu messages    : 28122
[drobotics_vio_node-1]   image messages  : 2821
[drobotics_vio_node-1]   skipped         : 0
```
Close that terminal after it ends.

Next, stop the recorder with **Ctrl+C**, then check that the output bag contains `/drobotics_vio/poseimu`.

```bash
ros2 bag info ~/lp2-vio/offline
```

Expected output:

```output
Files:             offline_0.db3
Bag size:          1.2 MiB
Storage id:        sqlite3
Duration:          248.797243354s
Start:             Dec 10 2026 23:35:21.992832491 (1796916921.992832491)
End:               Dec 10 2026 23:39:30.790075845 (1796917170.790075845)
Messages:          2799
Topic information: Topic: /drobotics_vio/poseimu | Type: geometry_msgs/msg/PoseWithCovarianceStamped | Count: 2799 | Serialization Format: cdr
```

## Compare the trajectory with the ground truth

On your **workstation**, copy the recorded bag. Replace `<x5-user>` and `<x5-address>` with your RDK X5 username and IP address.

```bash
scp -r "<x5-user>@<x5-address>:lp2-vio/offline" "$HOME/tumvi/vio-offline"
```

Download the comparison script and run it with the Python environment from the previous page. It pairs `/drobotics_vio/poseimu` messages with ground-truth poses by timestamp and aligns the two trajectories. The root mean square error (RMSE) summarizes the distances between the matched positions.

{{< tabpane code=true >}}
  {{< tab header="Linux or macOS" language="bash">}}
release_url="https://github.com/arm-education/visual-inertial-odometry-on-rdk-x5/releases/download/v1.0.1"
curl -fL "$release_url/eval_vio_vs_mocap.py" -o "$HOME/tumvi/eval_vio_vs_mocap.py"
"$HOME/tumvi/venv/bin/python" "$HOME/tumvi/eval_vio_vs_mocap.py" \
  "$HOME/tumvi/vio-offline" "$HOME/tumvi/dataset-room1_512_16/mav0" \
  --plot "$HOME/tumvi/vio-offline-trajectory.png"
  {{< /tab >}}
  {{< tab header="Windows PowerShell" language="powershell">}}
$releaseUrl = "https://github.com/arm-education/visual-inertial-odometry-on-rdk-x5/releases/download/v1.0.1"
$workDir = "$HOME\tumvi"
curl.exe -fL "$releaseUrl/eval_vio_vs_mocap.py" -o "$workDir\eval_vio_vs_mocap.py"
& "$workDir\venv\Scripts\python.exe" "$workDir\eval_vio_vs_mocap.py" `
  "$workDir\vio-offline" "$workDir\dataset-room1_512_16\mav0" `
  --plot "$workDir\vio-offline-trajectory.png"
  {{< /tab >}}
{{< /tabpane >}}

The expected output is similar to the following.

```output
poses: 2799, matched to ground truth: 2742
ATE: rmse=0.274 m  median=0.181 m  max=0.586 m
path length: estimate=144.3 m  ground truth=146.4 m
Plot saved to <path-to-tumvi>/vio-offline-trajectory.png
```

Open the comparison plot on your workstation.

{{< tabpane code=true >}}
  {{< tab header="Linux" language="bash">}}
xdg-open "$HOME/tumvi/vio-offline-trajectory.png"
  {{< /tab >}}
  {{< tab header="macOS" language="bash">}}
open "$HOME/tumvi/vio-offline-trajectory.png"
  {{< /tab >}}
  {{< tab header="Windows PowerShell" language="powershell">}}
Invoke-Item "$HOME\tumvi\vio-offline-trajectory.png"
  {{< /tab >}}
{{< /tabpane >}}

The plot shows the aligned paths and the position error over time.

![Two charts for the offline bag mode run on TUM-VI room1. On the left, a top view of the x-y positions in meters: the gray ground truth and the blue VIO estimate after alignment form overlapping loops of about four by three meters, starting and ending near x 0.85, y minus 0.25. On the right, the position error in meters against dataset time in seconds: it stays mostly between 0.05 and 0.25 meters until about 85 seconds, then rises to between 0.3 and 0.59 meters, with a dashed line at the RMSE of 0.274 meters.#center](images/vio-vs-ground-truth.png "The VIO trajectory against the motion capture ground truth, offline bag mode")

## Replay the bag in real time

On the **RDK X5**, start VIMS and wait for `VioNode start!`. In this mode, the node receives images and IMU readings from ROS 2 topics.

```bash
ros2 launch drobotics_vio subscribe.launch.py \
  config_path:=$HOME/lp2-tumvi/config/tumvi_512/estimator_config.yaml \
  auto_gen_config:=False downsample_cameras_already:=False \
  base_to_imu_tf_required:=False use_sim_time:=True
```

### Connect Foxglove

In another terminal on the **RDK X5**, after you source the environment, start the bridge.

```bash
ros2 run foxglove_bridge foxglove_bridge --ros-args -p port:=8765 -p address:=127.0.0.1
```

On your **workstation**, forward the bridge port over SSH. Leave this terminal open while you use Foxglove.

```bash
ssh -N -L 8765:127.0.0.1:8765 "<x5-user>@<x5-address>"
```

Open the **Foxglove** desktop app and connect to `ws://127.0.0.1:8765`. Set up the panels before playing the bag.

| Measurement | Offline bag mode | Real-time replay |
| --- | --- | --- |
| Frames that reached the estimator | 2,821 of 2,821 | about 1,300 of 2,821 |
| Poses per second of dataset time | 20 | 9.1 to 9.3 |
| Frames processed per second of wall-clock time | about 11 | about 9 |
| ATE (RMSE) | 0.274 m in every run | 0.35 to 0.57 m |
| Wall-clock time for the sequence | about 254 s | 141 s |

The node needs about 115 milliseconds for a frame on average in real-time replay, while a new frame arrives every 50 milliseconds. When frames pile up in its image queue, the node drops the older ones, so it processes about every second frame. Which frames it drops depends on timing, so the error is different in every run. The next page measures where this time goes.

{{% notice Note %}}
If you combine the two images side by side instead of one above the other, the node still runs and publishes poses, but the error is much larger. In one run with a side-by-side image, the ATE was 1.23 m. The node expects the left image on top.
{{% /notice %}}

{{% notice Note %}}
This replay doesn't build a 3D map. Mapping in VIMS uses depth from StereoNet, which runs on the BPU, and StereoNet doesn't accept the `mono8` images in this bag. Mapping with the replayed dataset hasn't been verified.
{{% /notice %}}

## View the trajectory on your workstation

### Play the bag

In a third terminal on the **RDK X5**, play the bag. The `--clock` option publishes the bag time on `/clock`, which VIMS uses to timestamp the path.

```bash
ros2 bag play ~/lp2-tumvi/room1_512_vertical --clock
```

![Foxglove connected to the RDK X5 during real-time replay of TUM-VI room1. The Image panel on the left shows the trackhist image, with the left camera on top and the right camera below, and the tracked features drawn on both. The 3D panel on the right shows the VIO trajectory in the odom frame as a dense set of loops a few meters across, with the current pose drawn as axes.#center](images/foxglove-trajectory-trackhist.png "The trajectory and the tracked features in Foxglove during real-time replay")

Frames arrive at 20 fps during playback. When VIMS falls behind, it drops older frames from its queue. When you finish viewing, stop the node, bridge, and SSH tunnel with **Ctrl+C** in their terminals.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| `ros2 bag play` or offline bag mode can't open the bag | Run `ros2 bag info ~/lp2-tumvi/room1_512_vertical`. If it fails, verify the checksum and extract the archive again as shown on page 3. |
| The node prints `VIO not initialized` for every frame | Check that the bag contains `/drobotics_imu/bmi08x_imu` and that `use_sim_time:=True` is set. For real-time replay, use `ros2 bag play ... --clock`. |
| Foxglove shows no VIO topics | Source the page 2 environment in each RDK X5 terminal. Check that VIMS, the bridge, and the SSH tunnel are running, and connect Foxglove to `ws://127.0.0.1:8765` before playback. |
| The node exits right after it starts | Check that `config_path` points to the `estimator_config.yaml` from page 3 and that `auto_gen_config:=False` is set. |

## What you have accomplished

You measured the position error of an offline replay and viewed the estimated path and tracked features in Foxglove. On the next page, you measure how much CPU and memory the VIO node uses during real-time replay.
