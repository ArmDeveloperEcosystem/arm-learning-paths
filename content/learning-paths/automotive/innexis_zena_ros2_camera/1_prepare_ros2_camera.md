---
title: Prepare the Zena CSS ROS 2 environment
description: Build a ROS 2 Jazzy container image with Podman in the Arm Zena CSS guest to run the camera publisher and motion node.
weight: 2
layout: learningpathall
---

## What you'll build

You'll build a ROS 2 Jazzy container image in the Arm Zena CSS guest. You'll use the image to run the following components for motion detection on the virtual platform:

- A camera publisher that sends frames on `/image`
- A motion node that compares adjacent frames and publishes Boolean results on `/motion`

Before starting this Learning Path, ensure that you've completed the following steps in order:

1. [Create an Arm Zena CSS virtual platform on Siemens Innexis ANA](/learning-paths/automotive/innexis_ana_zena/)
2. Virtual camera setup and moving-traffic video steps in [Build a camera-to-VLM pipeline on Arm Zena CSS](/learning-paths/automotive/innexis_zena_camera_vlm/)

You should use a single Arm Zena CSS guest for these Learning Paths. Keep it running throughout.

Continue with your Zena CSS guest configured and running. Disable its **Auto Shutdown** setting so that it doesn't stop before you finish.

Before continuing, inspect a guest frame and confirm that `/dev/video0` receives the moving-traffic video. The ROS 2 publisher reads frames directly from that device.

![Flow from ANA video input through the Zena guest camera and ROS 2 image publisher to the motion application and Bool topic#center](ros2_camera_application_flow.svg "Virtual camera to ROS 2 motion application")

The checks in this Learning Path show how the application behaves in this virtual platform configuration.

## Build the ROS 2 container image

In the Zena guest, create a work directory and a `Containerfile`:

```bash
mkdir -p /root/zena-ros-camera/results
cat > /root/zena-ros-camera/Containerfile <<'EOF'
FROM docker.io/library/ros:jazzy-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends ros-jazzy-image-tools && rm -rf /var/lib/apt/lists/*
EOF
```

The `Containerfile` defines the container image for both ROS 2 nodes. It starts from the ROS 2 Jazzy base image and adds the official [`image_tools` package](https://github.com/ros2/demos/tree/jazzy/image_tools). The package supplies `cam2image`.

Keeping this setup in a file lets you rebuild the same application environment. You don't need to install ROS 2 packages into the Edge Workload Abstraction and Orchestration Layer (EWAOL) guest OS.

`--no-install-recommends` avoids extra suggested packages. Removing the APT lists at the end avoids retaining their download data in the image.

The `docker.io` prefix identifies the image registry. You don't need the Docker daemon.

Build the container with Podman:

```bash
podman build -t zena-ros-camera:jazzy -f /root/zena-ros-camera/Containerfile /root/zena-ros-camera
```

The output is similar to:

```output
COMMIT zena-ros-camera:jazzy
Successfully tagged localhost/zena-ros-camera:jazzy
```

The example run installed `ros-jazzy-image-tools 0.33.11-1noble.20261105.204646`. Package versions and image IDs might change when the base image or package repository changes.

## What you've accomplished and what's next

You've prepared a ROS 2 container in the Zena guest.

Next, you'll use the container to publish frames from the existing virtual camera.
