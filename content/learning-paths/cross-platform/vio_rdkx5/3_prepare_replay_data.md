---
title: Prepare the TUM-VI dataset
description: Download a prepared ROS 2 bag and matching calibration, configure VIMS for replay on the RDK X5, and set up the ground truth for trajectory evaluation.
weight: 4

layout: "learningpathall"
---

## Overview

![Two grayscale stereo pairs show a checkerboard wall in the first row and a workbench in the second. Each row shows the left camera view on the left and the right camera view on the right.#center](images/tumvi-room1-stereo-samples.png "Two moments from the room1 stereo recording, with a left and right camera view side by side in each row.")

The stereo images and IMU readings used in this Learning Path have been conveniently pre-packaged into a [ROS 2 bag](https://github.com/ros2/rosbag2/blob/rolling/README.md), a recording of messages that ROS 2 can play back. The bag preserves the original timestamps and stacks each pair of 512 × 512 grayscale images into one image, with the left view above the right.

{{% notice Note %}}
If you want to learn how to prepare your own replay data, the following guide is a good startpoint: [Write to a ROS 2 bag from Python](https://repo.test.ros2.org/en/humble/Tutorials/Advanced/Recording-A-Bag-From-Your-Own-Node-Py.html#record-synthetic-data-from-an-executable).
{{% /notice %}}

## Download and check the bag

On the **RDK X5**, download the prepared bag and its checksum. Allow about 3 GB for the download and extracted files. The checksum must pass before the archive is extracted.

```bash
replay_dir="$HOME/lp2-tumvi"
release_url="https://github.com/arm-education/visual-inertial-odometry-on-rdk-x5/releases/download/v1.0.0"
mkdir -p "$replay_dir"
cd "$replay_dir"
curl -fLO "$release_url/rdkx5-vio-room1-v1.0.0.tar.gz"
curl -fLO "$release_url/SHA256SUMS"
sha256sum -c SHA256SUMS && tar -xzf rdkx5-vio-room1-v1.0.0.tar.gz
```

Load the environment from the previous page and check that ROS 2 can read the extracted bag.

```bash
source "$HOME/vims-replay/setup.bash"
ros2 bag info "$replay_dir/room1_512_vertical"
```

Check the two topics and their message counts in the output.

```output
Files:             room1_512_vertical.db3
Bag size:          1.4 GiB
Storage id:        sqlite3
Duration:          141.050428000s
...
Messages:          30943
Topic information: Topic: /sub_image_combine_raw | Type: sensor_msgs/msg/Image | Count: 2821 | Serialization Format: cdr
                   Topic: /drobotics_imu/bmi08x_imu | Type: sensor_msgs/msg/Imu | Count: 28122 | Serialization Format: cdr
```

## Configure VIMS for the replay

VIMS ships an estimator configuration for the SC132GS stereo camera. For this replay, use the calibration for the cameras and IMU that recorded `room1`.

In the same terminal on the **RDK X5**, download the two calibration files into the directory that will hold the estimator configuration.

```bash
config_dir="$replay_dir/config/tumvi_512"
mkdir -p "$config_dir"
cd "$config_dir"
curl -fLO "$release_url/tumvi_512-camchain-imucam.yaml"
curl -fLO "$release_url/tumvi_512-imu.yaml"
```

Create `estimator_config.yaml` from the installed VIMS template. These settings point VIMS to the two calibration files, select the recorded IMU, and keep the images at their recorded resolution.

```bash
template="$HOME/vims-replay/install/share/drobotics_vio/config/sc132gs_stereo/estimator_config.yaml"
sed \
  -e 's/^verbosity:.*/verbosity: "INFO"/' \
  -e 's/^print_color:.*/print_color: false/' \
  -e 's/^use_local_imu:.*/use_local_imu: false/' \
  -e 's/^gravity_mag:.*/gravity_mag: 9.81/' \
  -e 's/^track_frequency:.*/track_frequency: 20.0/' \
  -e 's/^downsample_cameras:.*/downsample_cameras: false/' \
  -e 's/^downsample_cameras_already:.*/downsample_cameras_already: false/' \
  -e 's/^relative_config_imucam:.*/relative_config_imucam: "tumvi_512-camchain-imucam.yaml"/' \
  -e 's/^relative_config_imu:.*/relative_config_imu: "tumvi_512-imu.yaml"/' \
  "$template" > estimator_config.yaml
```

## Prepare the ground truth

On your **workstation**, download the motion-capture CSV for the ground truth comparison.

{{< tabpane code=true >}}
  {{< tab header="Linux or macOS" language="bash">}}
release_url="https://github.com/arm-education/visual-inertial-odometry-on-rdk-x5/releases/download/v1.0.0"
mocap_dir="$HOME/tumvi/dataset-room1_512_16/mav0/mocap0"
mkdir -p "$mocap_dir"
curl -fL "$release_url/tumvi-room1-ground-truth.csv" -o "$mocap_dir/data.csv"
  {{< /tab >}}
  {{< tab header="Windows PowerShell" language="powershell">}}
$releaseUrl = "https://github.com/arm-education/visual-inertial-odometry-on-rdk-x5/releases/download/v1.0.0"
$mocapDir = "$HOME\tumvi\dataset-room1_512_16\mav0\mocap0"
New-Item -ItemType Directory -Path $mocapDir -Force | Out-Null
curl.exe -fL "$releaseUrl/tumvi-room1-ground-truth.csv" -o "$mocapDir\data.csv"
  {{< /tab >}}
{{< /tabpane >}}

Then, create a Python virtual environment. The trajectory comparison script on the next page uses `rosbags` 0.9.23, NumPy, and Matplotlib.

{{< tabpane code=true >}}
  {{< tab header="Linux or macOS" language="bash">}}
python3 -m venv "$HOME/tumvi/venv"
"$HOME/tumvi/venv/bin/python" -m pip install "rosbags==0.9.23" numpy matplotlib
  {{< /tab >}}
  {{< tab header="Windows PowerShell" language="powershell">}}
python -m venv "$HOME\tumvi\venv"
& "$HOME\tumvi\venv\Scripts\python.exe" -m pip install "rosbags==0.9.23" numpy matplotlib
  {{< /tab >}}
{{< /tabpane >}}

On the next page, you will run VIMS with the prepared bag and compare its estimated trajectory with the ground truth.
