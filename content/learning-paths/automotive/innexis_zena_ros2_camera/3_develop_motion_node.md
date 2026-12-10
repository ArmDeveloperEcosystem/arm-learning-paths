---
title: Develop a ROS 2 motion event node
description: Subscribe to virtual camera images, publish motion events, and inspect one frame received by the ROS 2 application.
weight: 4
layout: learningpathall
---

## Create an event node

You'll create a node that reads `/image` and publishes motion results on `/motion`. It saves the first frame that it receives for inspection.

Keep the camera publisher running. In the Zena guest, use a text editor to save the following program as `/root/zena-ros-camera/motion_event.py`:

```python
import hashlib

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Bool

DEFAULT_THRESHOLD = 8.0


class MotionEvent(Node):
    def __init__(self):
        super().__init__('motion_event')
        self.previous = None
        self.frame_count = 0
        self.saved_frame = False
        self.publisher = self.create_publisher(Bool, '/motion', 10)
        self.subscription = self.create_subscription(Image, '/image', self.on_image, 10)
        self.get_logger().info(f'threshold={DEFAULT_THRESHOLD}')

    def on_image(self, msg):
        if msg.encoding not in ('rgb8', 'bgr8') or msg.step < msg.width * 3:
            self.get_logger().error(
                f'Unsupported image encoding or step: {msg.encoding}, {msg.step}'
            )
            return

        data = msg.data
        if not self.saved_frame:
            with open('/work/results/ros-first-frame.ppm', 'wb') as output:
                output.write(f'P6\n{msg.width} {msg.height}\n255\n'.encode())
                for y in range(msg.height):
                    row = bytearray(data[y * msg.step:y * msg.step + msg.width * 3])
                    if msg.encoding == 'bgr8':
                        row[0::3], row[2::3] = row[2::3], row[0::3]
                    output.write(row)
            self.saved_frame = True

        samples = bytearray()
        for y in range(0, msg.height, max(1, msg.height // 30)):
            offset = y * msg.step
            for x in range(0, msg.width, max(1, msg.width // 40)):
                i = offset + x * 3
                samples.append((data[i] + data[i + 1] + data[i + 2]) // 3)

        if self.previous is not None and len(samples) == len(self.previous):
            delta = sum(
                abs(a - b) for a, b in zip(samples, self.previous)
            ) / len(samples)
            moving = delta >= DEFAULT_THRESHOLD
            self.publisher.publish(Bool(data=moving))
            self.frame_count += 1
            if self.frame_count % 10 == 0:
                digest = hashlib.sha256(samples).hexdigest()[:12]
                self.get_logger().info(
                    f'frame={self.frame_count} mean_delta={delta:.2f} '
                    f'motion={moving} sample_sha256={digest}'
                )
        self.previous = samples


def main():
    rclpy.init()
    node = MotionEvent()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
```

The node receives `/image` as `sensor_msgs/msg/Image`. It samples pixels from adjacent frames, calculates their average grayscale difference, and publishes `std_msgs/msg/Bool` on `/motion`. `DEFAULT_THRESHOLD = 8.0` decides when the sampled difference counts as motion.

The program also saves its first received frame as a Portable Pixmap (PPM) file at `/work/results/ros-first-frame.ppm`. Use this file to inspect what the ROS 2 subscriber received. This exercise demonstrates simple motion detection on the virtual platform.

Check the Python syntax in the Zena guest:

```bash
python3 -m py_compile /root/zena-ros-camera/motion_event.py
```

### Run the node

Start the application container while the camera publisher continues to run:

```bash
podman run -d --name zena-motion-detector --net=host --ipc=container:zena-camera-publisher -v /root/zena-ros-camera:/work:rw localhost/zena-ros-camera:jazzy bash -lc 'source /opt/ros/jazzy/setup.bash ; exec python3 /work/motion_event.py'
podman logs --tail 10 zena-motion-detector
```

`-v` maps the guest directory to `/work` so that the container can read the Python file and save its result. With `--ipc=container:zena-camera-publisher`, the two containers share an interprocess communication (IPC) namespace. This allows the containers to exchange camera frames over Fast DDS shared memory. For more information, see [Fast DDS shared memory in containers](https://fast-dds.docs.eprosima.com/en/v2.14.7/docker/shm_docker.html).

The log should first show `threshold=8.0`, then entries containing `frame`, `mean_delta`, and `motion`. If the container has just started, run `podman logs --tail 10 zena-motion-detector` again after it receives frames. An entry means that the callback processed an image.

### Check the application result

Enter the detector container and load ROS 2:

```bash
podman exec -it zena-motion-detector bash
source /opt/ros/jazzy/setup.bash
```

Check which node publishes on `/motion` and receive one message:

```bash
ros2 topic info /motion -v
ros2 topic echo /motion --once
exit
```

`ros2 topic info /motion -v` should report `std_msgs/msg/Bool` and one publisher named `motion_event`. `ros2 topic echo /motion --once` receives one `Bool` message, which can be `data: false` or `data: true` depending on the current frame.

The saved `.ppm` file in the guest is `/root/zena-ros-camera/results/ros-first-frame.ppm`. To copy it to your local machine, follow the file-transfer procedure in [Capture and inspect one frame](/learning-paths/automotive/innexis_zena_camera_vlm/3_capture_a_frame/). Also follow the procedure that's described in [Share a file with the Zena CSS guest](/learning-paths/automotive/innexis_ana_zena/5_share_and_verify/).

Open the image and confirm that it shows the configured traffic scene. The following example is a 640 × 480 JPEG that's converted from the saved `.ppm` file:

![First frame saved by the ROS 2 motion node, showing lanes of cars and trucks at a traffic light#center](ros-first-frame.jpg "ROS 2 frame from the CC0 rush-hour video by Taurus Media Technik")

The frame comes from the [CC0 rush-hour source video](https://commons.wikimedia.org/wiki/File:Video_Codec_Test_rush_hour_1080p25.y4m.webm) that was used in [Build a camera-to-VLM pipeline on Arm Zena CSS](/learning-paths/automotive/innexis_zena_camera_vlm/6_analyze_moving_scene/).

## What you've accomplished and what's next

You've turned the virtual camera frames into a ROS 2 application output and checked an image received by the application.

Next, you'll change one decision threshold and rerun the node.
