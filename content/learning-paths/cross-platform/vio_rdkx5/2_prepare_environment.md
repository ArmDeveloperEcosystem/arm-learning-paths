---
title: Prepare the RDK X5
description: Set up VIMS for dataset replay on an existing RDK X5 installation and prepare Foxglove to view the trajectory.
weight: 3

layout: "learningpathall"
---

## Overview

If you need to set up the board first, download the [RDK OS 3.5.0 Desktop image](https://archive.d-robotics.cc/downloads/os_images/rdk_x5/rdk_os_3.5.0-2026-4-9/rdk-x5-ubuntu22-preinstalled-desktop-3.5.0-arm64.img.xz) and follow the [RDK X5 Quick Start](https://developer.d-robotics.cc/rdk_x_doc/en/Quick_start/) to flash the image and connect over SSH.

On the **RDK X5**, sign in and check your installed versions.

```bash
cat /etc/version
dpkg-query -W -f='${Package} ${Version}\n' tros-humble
```

The output is similar to the following.

```output
3.5.0
tros-humble 2.5.2-jammy.20260313.064039
```

### Download Foxglove

On your **workstation**, [download and install the Foxglove desktop app](https://foxglove.dev/download). Foxglove is a cross-platform visualization and debugging app for robotics. It provides a suite of tools to quickly understand what your robot is doing in real time. It can inspect your robotics data via a running ROS connection (i.e. a live robot, simulation, etc.) or from a recorded ROS .bag file. In this learning path, you will use it to view the trajectory and tracked features during replay from a recorded ROS bag. 

## Extract VIMS

On the **RDK X5**, download VIMS 0.0.6 and its published checksum. The following commands verify the archive before extracting it to `~/vims-replay/install`.

```bash
mkdir -p "$HOME/vims-replay"
(
  cd "$HOME/vims-replay" &&
  vims_url=https://archive.d-robotics.cc/TogetheROS/files/vision_mobile_solution/install-vims-v0.0.6.tar.gz &&
  wget -O install-vims-v0.0.6.tar.gz.sha256 "${vims_url}.sha256" &&
  wget -O install-vims-v0.0.6.tar.gz "$vims_url" &&
  sha256sum -c install-vims-v0.0.6.tar.gz.sha256 &&
  tar --no-same-owner -xzf install-vims-v0.0.6.tar.gz
)
```

The checksum check prints this line when it passes.

```output
install-vims-v0.0.6.tar.gz: OK
```

## Download the ROS 2 dependencies

VIO on the RDK X5 makes use of the ROS 2 image transport library (`ros-humble-image-transport`). The Foxglove Bridge package is responsible for sending the VIO topics from the X5 to your workstation.

On the **RDK X5**, download and extract both packages and the bridge's extra dependencies:

```bash
(
  set -e
  cd "$HOME/vims-replay"
  mkdir -p ros-deps
  download_dir=$(mktemp -d "$HOME/vims-replay/debs.XXXXXXXX")
  cd "$download_dir"
  apt-get download ros-humble-image-transport ros-humble-foxglove-bridge \
    ros-humble-libcurl-vendor ros-humble-resource-retriever ros-humble-rosx-introspection
  for package in ./*.deb; do
    dpkg-deb -x "$package" "$HOME/vims-replay/ros-deps"
  done
)
```

{{% notice Note %}}
The tested package versions were image transport 3.1.13 and Foxglove Bridge 3.6.3. If APT cannot find the packages, run `sudo apt-get update` to refresh the package lists and repeat the download.
{{% /notice %}}

## Set up the VIO environment

On the **RDK X5**, create the setup script. It loads TogetheROS.Bot, then makes VIMS and the extracted packages available in the current shell. All ROS 2 processes in the replay use the same domain and Fast DDS settings.

```bash
touch "$HOME/vims-replay/setup.bash"
```

Open `~/vims-replay/setup.bash` in a text editor, replace its contents with the script below, and save it.

```bash
source /opt/tros/humble/local_setup.bash || return
source "$HOME/vims-replay/install/local_setup.bash" || return

vio_ros_prefix="$HOME/vims-replay/ros-deps/opt/ros/humble"
export AMENT_PREFIX_PATH="$vio_ros_prefix${AMENT_PREFIX_PATH:+:$AMENT_PREFIX_PATH}"
export LD_LIBRARY_PATH="$vio_ros_prefix/lib:$vio_ros_prefix/lib/aarch64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
unset vio_ros_prefix

unset FASTRTPS_DEFAULT_PROFILES_FILE FASTDDS_DEFAULT_PROFILES_FILE
unset RMW_FASTRTPS_USE_QOS_FROM_XML SKIP_DEFAULT_XML ROS_DISCOVERY_SERVER
export ROS_DOMAIN_ID=47
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
```

Source the script now and in each new **RDK X5** terminal you use for VIO. In the current terminal, check that ROS 2 finds the packages in your home directory.

```bash
source "$HOME/vims-replay/setup.bash"
ros2 pkg prefix drobotics_vio
ros2 pkg prefix foxglove_bridge
```

The output is similar to the following:

```output
/home/sunrise/vims-replay/install
/home/sunrise/vims-replay/ros-deps/opt/ros/humble
```

On the next page, you will prepare the stereo images and IMU data for replay.
