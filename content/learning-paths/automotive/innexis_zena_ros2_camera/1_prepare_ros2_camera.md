---
title: Prepare the Zena CSS ROS 2 environment
description: Build a ROS 2 Jazzy container image with Podman in the Arm Zena CSS guest to run the camera publisher and motion node.
weight: 2
layout: learningpathall
---

## Prepare the Zena CSS ROS 2 environment

Build a ROS 2 Jazzy container image in the Arm Zena CSS guest. You'll use it to run a camera publisher that sends frames on `/image` and a motion node that compares adjacent frames and publishes Boolean results on `/motion`. This learning path depends on having immediately completed the following two learning paths in this order:

1. [Create an Arm Zena CSS virtual platform on Siemens Innexis ANA](/learning-paths/automotive/innexis_ana_zena/)
2. [Build a camera-to-VLM pipeline on Arm Zena CSS](/learning-paths/automotive/innexis_zena_camera_vlm/)

It is highly recommended that you create a **single Arm Zena CSS guest** that you use for **both** learning paths above. Complete **both** learning paths in the order above and leave your Arm Zenna CCS image running throughout. Do not shutdown the environment. You can then easily proceed with this learning path having your CSS guest ready and properly configured. Please check your CSS guest **Auto Shutdown** setting and disable it to keep it from shutting your CSS guest down prematurely. 

This learning path switches to the ROS 2 steps as soon as you've inspected a guest frame and confirmed that `/dev/video0` is receiving the moving-traffic video. The ROS 2 publisher reads frames directly from that device.

![Flow from ANA video input through the Zena guest camera and ROS 2 image publisher to the motion application and Bool topic#center](ros2_camera_application_flow.svg "Virtual camera to ROS 2 motion application")

The checks in this Learning Path show how the application behaves in this virtual platform configuration.

### Build the ROS 2 container image

In the **Zena guest**, create a work directory and a Containerfile. The Containerfile is the recipe for the container image used by both ROS 2 nodes in this tutorial. It starts from the ROS 2 Jazzy base image and adds the official [`image_tools` package](https://github.com/ros2/demos/tree/jazzy/image_tools), which supplies `cam2image`. Keeping this setup in a file lets you rebuild the same application environment without installing ROS 2 packages into the EWAOL guest OS.

```bash
mkdir -p /root/zena-ros-camera/results
cat > /root/zena-ros-camera/Containerfile <<'EOF'
FROM docker.io/library/ros:jazzy-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends ros-jazzy-image-tools && rm -rf /var/lib/apt/lists/*
EOF
```

`--no-install-recommends` avoids extra suggested packages. Removing the APT lists at the end avoids retaining their download data in the image.

This tutorial uses Podman because it was available and tested in the Zena EWAOL guest. The `docker.io` prefix identifies the image registry; it does not require the Docker daemon. Docker was not tested for this run. Build the container:

```bash
podman build -t zena-ros-camera:jazzy -f /root/zena-ros-camera/Containerfile /root/zena-ros-camera
```

A successful build produces output similar to this example.

```output
COMMIT zena-ros-camera:jazzy
Successfully tagged localhost/zena-ros-camera:jazzy
```

The reported run installed `ros-jazzy-image-tools 0.33.11-1noble.20261105.204646`. Package versions and image IDs can change when the base image or package repository changes.

## What you've accomplished

You have prepared a ROS 2 container in the Zena guest. Next, use it to publish frames from the existing virtual camera.
