---
title: Understand stereo VIO on the RDK X5
description: Learn what visual-inertial odometry computes, how the D-Robotics VIMS solution is built on the RDK X5, which of its parts run on the Arm CPU and which run on the BPU, and why this Learning Path uses a replayed dataset.
weight: 2

layout: "learningpathall"
---

## What you will build

In this Learning Path, you will run a Visual-Inertial Odometry (VIO) workload on [D-Robotics' RDK X5](https://en.d-robotics.cc/rdkx5) and measure its performance cost on an Arm CPU.

[Visual-Inertial Odometry (VIO)](https://en.wikipedia.org/wiki/Visual_odometry) is a computer vision technique used for estimating a moving system's 3D position, orientation, and velocity by fusing camera images with inertial measurement unit (IMU) readings. It enables navigation in GPS-denied environments such as tunnels and dense urban areas.

With the help of [VIMS](https://d-robotics.github.io/tros_vims_doc/), a vision navigation software package from D-Robotics, you will feed a VIO node with a public dataset of synchronized stereo images and IMU data, and compare the estimated trajectory with ground truth (timestamped motion-capture recordings also included in the dataset).

![The left camera view moves through a room as a top-down plot traces the VIO estimate and the nearby motion-capture reference.#center](images/tumvi-room1-vio-replay.gif "Adapted from from the TUM-VI dataset by Schubert et al., showing VIO estimate vs Ground Truth")

The diagram below shows the workflow for this Learning Path. It also shows how a GS130WI camera, which also provides live IMU readings, could be used in a practical application:

![On the RDK X5, the Arm CPU replays stereo images and IMU data from a ROS 2 bag and runs the VIMS VIO node. The workstation uses Foxglove to visualize live and recorded robot data and is used to analyze trajectory error and performance. A dashed row shows the separate VIMS camera and mapping workflow.#center](images/vio-replay-workflow.png "The VIO replay workflow on the RDK X5")

## About the RDK X5

The RDK X5 is part of the D-Robotics RDK (Robot Developer Kit) family. It's a developer board built on the D-Robotics Sunrise 5 chip, with an 8-core Arm Cortex-A55 processor and dedicated hardware for tasks such as neural network inference and image processing.

![Top view of the RDK X5 with its power cable connected and its Ethernet and USB ports visible.#center](images/rdk_x5.jpg "D-Robotics RDK X5 development board")

To help with this Learning Path, the board features the following:

| RDK X5 feature | How this Learning Path uses it |
| --- | --- |
| 8-core Arm Cortex-A55 CPU, up to 1.5 GHz | Runs ROS 2 and the VIO node, which is the workload you measure |
| 8 GB of memory | Holds the VIO node and the replayed data |
| RDK OS 3.5 with TogetheROS.Bot 2.5.2 | Provides Ubuntu 22.04, ROS 2 Humble, and the TogetheROS packages that VIMS builds on |

The board also has two MIPI camera ports for stereo cameras such as the RDK Stereo Camera GS130WI, which this Learning Path doesn't need. For the full hardware description, see the [RDK X5 hardware introduction](https://developer.d-robotics.cc/rdk_x_doc/en/Quick_start/hardware_introduction/rdk_x5).

## About VIMS

VIMS is a visual mobility software package that D-Robotics provides on top of TogetheROS.Bot. The specific VIMS package used in this Learning Path is `drobotics_vio`. Based on [OpenVINS](https://docs.openvins.com/), an open-source filter-based VIO, this package provides the core VIO node needed in this Learning Path. See the [VIMS user manual](https://d-robotics.github.io/tros_vims_doc/) for more information.

Other VIMS packages include:

- `hobot_stereonet` (StereoNet): Provides depth estimation from two camera images with a neural network
- `rtabmap_slam` (RTAB-Map): Mapping, loop closure, and map storage
- `mipi_cam`: Driver for MIPI cameras such as the GS130WI, including its IMU

## Summary

The VIMS odometry node uses the RDK X5's Arm Cortex-A55 CPU to estimate a trajectory from stereo images and IMU readings. VIMS can combine that trajectory with depth estimates from StereoNet, which runs its neural network on the BPU, to build a map.

Next, you'll set up VIMS on the RDK X5 and install Foxglove so you can see the trajectory during replay.
