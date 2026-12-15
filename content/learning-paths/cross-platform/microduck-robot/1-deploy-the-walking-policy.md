---
title: Deploy MicroDuck’s walking policy in MuJoCo
description: Deploy the pretrained velstand policy with Pollen’s robotd service, command a simulated MicroDuck to walk forwards, and measure how far it travels.
slug: deploy-the-walking-policy
weight: 2
layout: learningpathall
---

## What is MicroDuck?

[MicroDuck](https://pollen-robotics.com/microduck/) is a 25 cm tall, open-source bipedal (two-legged) robot from Pollen Robotics, part of Hugging Face. Developers can deploy [pretrained policies](https://huggingface.co/pollen-robotics/microduck-policies) for behaviours such as walking and sitting, fine-tune existing policies, train new ones, and share them with the community.

MicroDuck weighs 800 g and has 15 servo motors, a head-mounted camera, a light detection and ranging (LiDAR) sensor and two inertial measurement units (IMUs). The camera captures images and the IMUs sense acceleration and rotation. The LiDAR sensor measures distance using time of flight (ToF), the time it takes a pulse of laser light to reach a surface and reflect back to the sensor.

Its onboard [Rockchip RK3566](https://www.rock-chips.com/a/en/products/RK35_Series/2021/0113/1274.html) contains a quad-core Arm Cortex-A55 CPU and an Arm Mali-G52 GPU.

![MicroDuck faces the camera.#center](assets/microduck-front.jpg "Pollen Robotics’ MicroDuck in MuJoCo.")

## What you’ll do

You’ll use two pretrained policies to help a simulated MicroDuck find its seat at a concert. You don’t need a physical robot or a GPU.

First, you’ll configure `robotd`, Pollen’s robot control **daemon**, to run the pretrained `velstand` policy. A daemon is a service that runs in the background and responds to requests from other programs. You’ll send a speed command and check how far MicroDuck estimates it walked across an empty floor in three seconds.

Then, you’ll run a Python application that uses the same walking policy to guide MicroDuck along a row of chairs. You’ll see how the application uses depth to check the aisle and avoid obstacles, reads printed numbers with OpenCV, and requests a second policy to sit down and stand up if the number is still hidden.

## What is a robot policy?

When you walk, you rarely think about which muscles to flex or how far to bend each knee. You learnt to coordinate those movements as you took your first steps. Now you can decide where to go and how fast to walk.

MicroDuck also needs to coordinate its movements to stay balanced. You give it a high-level command, such as a forward speed. Its walking policy uses that command and observations of the robot’s current state, including the positions and speeds of its joints, to choose how to move them.

MicroDuck’s walking policy is both a **machine learning (ML) model** and a **policy**. An ML model learns a relationship between inputs and outputs during training. A policy specifies how to choose an action from an observation. You can write a policy as a set of rules or train an ML model to choose the actions.

When MicroDuck takes its first step, the policy’s outputs guide the motors as the robot shifts its weight onto one foot. Even if the speed command stays the same, the robot’s balance has changed. The next time the policy runs, it uses the updated joint positions and velocities to choose the next action.

At each update, the walking policy receives 61 input values. Fourteen of these describe the current positions of the joints, such as ankle, knee, and hip, relative to MicroDuck’s default pose. The policy returns 14 joint actions, one for each joint it controls. Each action sets a target relative to that joint’s default position.

![MicroDuck walks in slow motion. A walking policy takes speed and position inputs, and sets new position targets, continuously updating.#center](assets/walking-policy.gif "One simulated second of walking, slowed down five times, with changing joint positions.")

The angles above the policy show the measured positions of three joints. The coloured traces below show how their target positions change relative to the home pose as MicroDuck walks.

Pollen Robotics trained the walking policy using reinforcement learning. During training, a simulated robot tries different actions and receives feedback in the form of a reward. For walking, the reward can reflect how closely the robot follows a speed command while staying upright. Over many trials, the training algorithm uses these rewards to adjust the model’s weights.

 On a physical MicroDuck, the onboard Arm Cortex-A55 CPU runs the control loop and policy inference together and the walking policy needs no dedicated AI accelerator.

## What is MuJoCo?

[MuJoCo](https://mujoco.readthedocs.io/) is an open-source physics engine from Google DeepMind, used for simulating articulated bodies such as robots. It can model joints, contacts, gravity, and rigid-body dynamics. This makes MuJoCo useful for robotics prototyping, control development, reinforcement learning, and safety testing before hardware is available.

Pollen’s XML model describes MicroDuck’s body, including the mass of each part, the joints, and the motors that drive them. When the walking policy moves a leg, MuJoCo calculates how the foot pushes against the floor and how the rest of the body moves.

![The walking script requests 0.29 m/s. MicroDuck’s robotd service runs the walking policy and sends joint targets to MuJoCo. Simulated joint and inertial measurements return to robotd.#center](assets/robot-interface.png)

In this example, `walk.py` sends a speed command to `robotd`. The service runs the walking policy and sends joint targets to the simulated robot. MuJoCo calculates how the robot moves and returns sensor readings for the next policy update.

## Set up your machine and download the example

Install Docker for your operating system.

{{< tabpane-normal >}}
{{< tab header="macOS" >}}
On Apple silicon, [install Docker Desktop for macOS](/install-guides/docker/docker-desktop/).
{{< /tab >}}
{{< tab header="Windows" >}}
On Windows, install [Ubuntu on WSL 2](https://learn.microsoft.com/en-us/windows/wsl/install) and [Docker Desktop for Windows](/install-guides/docker/docker-desktop/). Use the WSL 2 engine and [enable Docker integration for Ubuntu](https://docs.docker.com/desktop/features/wsl/).
{{< /tab >}}
{{< tab header="Linux" >}}
On Linux, [install Docker Engine](/install-guides/docker/docker-engine/).
{{< /tab >}}
{{< /tabpane-normal >}}

Download the [MicroDuck example](https://gitlab.arm.com/learning-code-examples/code-examples/-/archive/main/code-examples-main.tar.gz?path=learning-paths/cross-platform/microduck-robot) from Arm’s learning paths code examples GitLab repository. Run these commands in your host terminal. On Windows, use Ubuntu on WSL 2.

```bash
mkdir -p ~/microduck
cd ~/microduck
curl -fL 'https://gitlab.arm.com/learning-code-examples/code-examples/-/archive/main/code-examples-main.tar.gz?path=learning-paths/cross-platform/microduck-robot' -o microduck.tar.gz
tar -xzf microduck.tar.gz --strip-components=4
```

Build one image for both exercises. The first build compiles [Pollen’s MicroDuck services](https://github.com/pollen-robotics/microduck/blob/main/docs/robot/simulation.md) and a GStreamer video plugin, so it can take several minutes.

```bash
docker build -t microduck-example .
docker run --rm -it -v "$PWD:/lp" -w /lp microduck-example bash
```

Docker mounts your project directory at `/lp`. Files you create there remain on your computer when you exit.

{{% notice Note %}}
If you close the container, reopen it from your host terminal. The downloaded models and saved runs remain in the mounted folder.

```bash
cd ~/microduck
docker run --rm -it -v "$PWD:/lp" -w /lp microduck-example bash
```
{{% /notice %}}

## Configure robotd to run the walking policy

Inside the container, check the CPU architecture and download the robot model and pretrained policies.

```bash
uname -m
bash fetch.sh
```

The first command prints `aarch64` on Arm64 or `x86_64` on x86-64. The script retrieves [Pollen’s MuJoCo model and simulated body](https://github.com/pollen-robotics/microduck_rl/tree/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf) and verifies the checksums of [two pretrained ONNX policies](https://huggingface.co/pollen-robotics/microduck-policies).

```output
assets/velstand.onnx: OK
sit.onnx: OK
```

## Walk for three seconds

Run the walking example in the container.

```bash
python walk.py
```

In `daemon.py`, the example starts `robotd` with `--params` pointing to your configuration and `--sim` pointing to the local MuJoCo body server. The service uses ONNX Runtime on your CPU to run the policy selected by the `walk` setting. This exercise needs only the motion service.

Look for these lines. Your distance may vary.

```output
Active policy: walk
Estimated forward displacement: 0.40 m
```

Open `runs/walk-0.29.mp4` on your host to watch the replay.

{{% notice Note %}}
The example saves a copy of the robot’s position, orientation and joint positions at each update. After the walk, `replay.py` uses MuJoCo to render those poses and FFmpeg to encode the MP4.
{{% /notice %}}

## Send a velocity command and read the result

Open `walk.py`. After 60 updates at zero speed to let MicroDuck settle, the program records the starting position and sends a forward command for 150 updates.

```python
start_x = state["odom"]["position"][0]
poses = []
for _ in range(150):
    robot.send("move", vx=speed, vy=0.0, vyaw=0.0)
    state = robot.state()
```

The Python client sends a `robot.move` request. The default `vx` is 0.29 m/s. Setting `vy` and `vyaw` to zero asks for no sideways motion or turning. The client subscribes to `robot.state` messages and reads the latest movement estimate from `odom`. Estimating movement from the robot’s sensors is called **odometry**.

## What you've accomplished

You’ve deployed the walking policy through `robotd` and verified movement using the robot’s estimated position. Keep the container open. Next, you'll run a Python application that integrates depth perception, number recognition, and localization tools.
