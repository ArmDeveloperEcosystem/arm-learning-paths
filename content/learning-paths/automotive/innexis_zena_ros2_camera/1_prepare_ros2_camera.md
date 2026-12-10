---
title: Prepare the Zena CSS ROS 2 environment
description: Build a ROS 2 Jazzy container image with Podman in the Arm Zena CSS guest to run the camera publisher and motion node.
weight: 2
layout: learningpathall
---

## What you'll build 

You'll build a ROS 2 Jazzy container image in the Arm Zena CSS guest. You'll use the image to run the following components:

- A camera publisher that sends frames on `/image`
- A motion node that compares adjacent frames and publishes Boolean results on `/motion`

Before starting this Learning Path, ensure that you've completed the following two Learning Paths in this order:

1. [Create an Arm Zena CSS virtual platform on Siemens Innexis ANA](/learning-paths/automotive/innexis_ana_zena/)
2. [Build a camera-to-VLM pipeline on Arm Zena CSS](/learning-paths/automotive/innexis_zena_camera_vlm/)

It's highly recommended that you create a single Arm Zena CSS guest for the Learning Paths. Leave your Arm Zenna CSS image running throughout. Don't shutdown the environment. 

Proceed with this Learning Path with your CSS guest ready and configured. Check your CSS guest **Auto Shutdown** setting and disable it to keep it from shutting your CSS guest down prematurely. 

You'll switch to the ROS 2 steps when you've inspected a guest frame and confirmed that `/dev/video0` is receiving the moving-traffic video. The ROS 2 publisher reads frames directly from that device.

![Flow from ANA video input through the Zena guest camera and ROS 2 image publisher to the motion application and Bool topic#center](ros2_camera_application_flow.svg "Virtual camera to ROS 2 motion application")

The checks in this Learning Path show how the application behaves in this virtual platform configuration.

### Build the ROS 2 container image

In the Zena guest, create a work directory and a Containerfile:

```bash
mkdir -p /root/zena-ros-camera/results
cat > /root/zena-ros-camera/Containerfile <<'EOF'
FROM docker.io/library/ros:jazzy-ros-base
RUN apt-get update && apt-get install -y --no-install-recommends ros-jazzy-image-tools && rm -rf /var/lib/apt/lists/*
EOF
```

The Containerfile is the recipe for the container image that's used by both ROS 2 nodes in this Learning Path. It starts from the ROS 2 Jazzy base image and adds the official [`image_tools` package](https://github.com/ros2/demos/tree/jazzy/image_tools), which supplies `cam2image`. Keeping this setup in a file lets you rebuild the same application environment without installing ROS 2 packages into the EWAOL guest OS.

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

Next, you'll use it to publish frames from the existing virtual camera.
