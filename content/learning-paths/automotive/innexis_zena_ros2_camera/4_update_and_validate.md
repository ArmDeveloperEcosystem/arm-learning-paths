---
title: Change and verify the ROS 2 motion threshold
description: Change the ROS 2 motion threshold on Arm Zena CSS and compare the node logs before and after the update.
weight: 5
layout: learningpathall
---

## Change the ROS 2 motion threshold

You'll compare the log and program before and after updating the motion threshold.

In the Zena guest, save both from the run with `DEFAULT_THRESHOLD = 8.0`:

```bash
podman logs zena-motion-detector > /root/zena-ros-camera/results/motion-before.log
cp /root/zena-ros-camera/motion_event.py /root/zena-ros-camera/motion_event.before.py
```

Use your guest text editor to change the following line in `/root/zena-ros-camera/motion_event.py`:

```python
DEFAULT_THRESHOLD = 2.0
```

The lower threshold marks smaller differences between adjacent frames as motion.

## Verify the threshold change

Confirm that this is the only program change and that Python accepts the edited file:

```bash
diff -u /root/zena-ros-camera/motion_event.before.py /root/zena-ros-camera/motion_event.py
python3 -m py_compile /root/zena-ros-camera/motion_event.py
```

The expected diff changes `DEFAULT_THRESHOLD` from `8.0` to `2.0`.

## Run the updated node

Remove the old detector container. Start a new container that reads the edited file from the guest directory. Keep `zena-camera-publisher` running:

```bash
podman rm -f zena-motion-detector
podman run -d --name zena-motion-detector --net=host --ipc=container:zena-camera-publisher -v /root/zena-ros-camera:/work:rw localhost/zena-ros-camera:jazzy bash -lc 'source /opt/ros/jazzy/setup.bash ; exec python3 /work/motion_event.py'
podman logs --tail 10 zena-motion-detector
```

The log should report `threshold=2.0` and continue recording `frame` and `mean_delta`.

Check a message from the new node:

```bash
podman exec -it zena-motion-detector bash
source /opt/ros/jazzy/setup.bash
ros2 topic echo /motion --once
exit
```

The output is similar to:

```output
data: true
---
```

`ros2 topic echo /motion --once` receives one result, so you can check that the new node still delivers `Bool` data. An individual value depends on the current video frame.

Save the updated node log in the Zena guest:

```bash
podman logs zena-motion-detector > /root/zena-ros-camera/results/motion-after.log
```

Read `mean_delta` and `motion` together in each log to see how the node classified the frames that it received. The video can be at a different position in each run. Use the logs to check individual decisions at each threshold.

## Stop the application and virtual platform

In the Zena guest, stop the application and camera publisher, then stop the guest camera bridge:

```bash
podman stop zena-motion-detector zena-camera-publisher
systemctl stop virtualcam-bridge@1.service
```

In Innexis **Lab Manager**, stop the virtual platform after you've saved the application source and logs.

## What you've accomplished

You've changed the ROS 2 motion threshold and verified output from the updated node. You've saved logs from both runs on the Zena CSS virtual platform.

For more ways to work with ROS 2 topics, see [ROS 2 Jazzy documentation](https://docs.ros.org/en/jazzy/).
