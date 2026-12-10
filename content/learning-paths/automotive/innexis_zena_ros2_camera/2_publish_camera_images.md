---
title: Publish virtual camera frames to ROS 2
description: Start a camera publisher and check the type, metadata, and arrival rate of the ROS 2 image topic.
weight: 3
layout: learningpathall
---


## Ensure the camera is set up

Ensure that the guest bridge is configured and running, as described in [Build a camera-to-VLM pipeline on Arm Zena CSS](/learning-paths/automotive/innexis_zena_camera_vlm/2_configure_virtual_camera/#start-the-guest-bridge-and-choose-the-file). 

If the bridge isn't set up and you try to invoke the container, it will immediately exit. 

## Publish virtual camera frames to ROS 2

In the Zena guest, start the camera publisher as a background container:

```bash
podman run -d --name zena-camera-publisher --net=host --device=/dev/video0 localhost/zena-ros-camera:jazzy bash -lc 'source /opt/ros/jazzy/setup.bash ; exec ros2 run image_tools cam2image'
```

`--device=/dev/video0` gives the container access to the guest camera. `--net=host` lets ROS 2 use the guest network. `ros2 run image_tools cam2image` starts the publisher that reads the camera and emits `/image`.

Ensure that the container is running:

```bash
podman ps -all
```

The output is similar to:

```output
CONTAINER ID  IMAGE                            COMMAND               CREATED        STATUS        PORTS       NAMES
ef41a68ea608  localhost/zena-ros-camera:jazzy  bash -lc source /...  5 seconds ago  Up 5 seconds              zena-camera-publisher
root@ana-rd-zena:~#
```

### Inspect the image topic

Enter the running publisher container and load the ROS 2 environment:

```bash
podman exec -it zena-camera-publisher bash
source /opt/ros/jazzy/setup.bash
```

List the available topics and their message types:

```bash
ros2 topic list -t
```

The output is similar to:

```output
/flip_image [std_msgs/msg/Bool]
/image [sensor_msgs/msg/Image]
/parameter_events [rcl_interfaces/msg/ParameterEvent]
/rosout [rcl_interfaces/msg/Log]
```

The topic list shows `/image` and its message type.

Inspect the topic endpoints and quality of service (QoS) settings:

```bash
ros2 topic info /image -v
```

The following output shows the publisher and settings for `/image`:

```output
Type: sensor_msgs/msg/Image

Publisher count: 1

Node name: cam2image
Node namespace: /
Topic type: sensor_msgs/msg/Image
Topic type hash: RIHS01_d31d41a9a4c4bc8eae9be757b0beed306564f7526c88ea6a4588fb9582527d47
Endpoint type: PUBLISHER
GID: 01.0f.43.39.1b.00.ed.a5.00.00.00.00.00.00.14.03
QoS profile:
  Reliability: RELIABLE
  History (Depth): UNKNOWN
  Durability: VOLATILE
  Lifespan: Infinite
  Deadline: Infinite
  Liveliness: AUTOMATIC
  Liveliness lease duration: Infinite

Subscription count: 0
```

Check that `cam2image` is publishing `/image`. The command also lists subscriber endpoints and QoS settings. The subscriber count might change as you run later steps. 

To confirm that a reader can receive a frame, request one message without printing its pixel array:

```bash
ros2 topic echo /image --once --no-arr
```

The output shows selected metadata fields from a received frame:

```output
header:
  stamp:
    sec: 1796835659
    nanosec: 562526805
  frame_id: camera_frame
height: 480
width: 640
encoding: bgr8
is_bigendian: 0
step: 1920
data: '<sequence type: uint8, length: 921600>
```

The 640 × 480 dimensions and `bgr8` encoding describe the delivered ROS 2 image. 

Finally, measure how frequently a subscriber receives messages:

```bash
ros2 topic hz /image
```

Press **Ctrl-C** to stop the query.

The subscriber reports an average arrival rate:

```output
average rate: 28.967
        min: 0.028s max: 0.072s std dev: 0.00800s window: 30
average rate: 28.607
        min: 0.028s max: 0.072s std dev: 0.00851s window: 59
average rate: 28.686
        min: 0.023s max: 0.072s std dev: 0.00779s window: 88
average rate: 28.783
        min: 0.023s max: 0.072s std dev: 0.00748s window: 118
average rate: 28.662
        min: 0.023s max: 0.072s std dev: 0.00778s window: 147
average rate: 28.685
        min: 0.023s max: 0.072s std dev: 0.00758s window: 176
average rate: 28.880
        min: 0.023s max: 0.072s std dev: 0.00709s window: 207
average rate: 28.916
        min: 0.023s max: 0.072s std dev: 0.00703s window: 23
```

The rate measures how quickly messages arrive at the ROS 2 subscriber in the virtual platform. This might vary between runs.

Now, type `exit` to leave the container shell. The background publisher continues running.

## What you've accomplished and what's next

You've checked both the ROS 2 image topic and message delivery from the virtual camera. 

Next, you'll subscribe to those images from an application node.
