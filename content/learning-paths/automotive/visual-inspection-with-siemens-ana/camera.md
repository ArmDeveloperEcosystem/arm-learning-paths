---
title: Generate the conveyor video and connect the camera
description: Generate a conveyor video, connect it to the Innexis virtual camera, and forward the inspection dashboard ports over SSH.
weight: 2
layout: learningpathall
---

## Generate camera input

You'll feed simulated conveyor footage into the Innexis virtual camera and use Qwen to inspect gears on the Zena virtual platform. Then, you'll compare a prediction with the batch manifest of the simulator.

Continue with your setup from the [introductory Innexis Learning Path](/learning-paths/automotive/innexis_ana_zena).

To generate input for your camera, complete the following steps:

1. On your host workstation, download [simulator.html from the example repository](https://gitlab.arm.com/learning-code-examples/code-examples/-/blob/main/learning-paths/automotive/visual-inspection-with-siemens-ana/samples/simulator.html) by using the GitLab **Download** button. The simulator generates a video of gears moving along a manufacturing line. Each gear has an engraved serial number and batch number. Broken teeth are the only defect in this example video.

2. Open the downloaded file in a desktop browser. Keep the following default settings for this run:

    - First batch number `26017`
    - 16 gears in total
    - Two gears with broken teeth

3. Select **Start run** to preview the conveyor. Look for missing or shortened teeth as the gears pass.

    ![Conveyor showing gears engraved with a serial number and batch number. Gear SG-1JRIA from batch 26017 has broken teeth, the single failure mode in this example.#center](gear-simulator.png "The first two gears have intact teeth. Gear SG-1JRIA from batch 26017 has jagged gaps around its rim where teeth have broken off.")

4. Select **Reset**, then **Download MP4**. Wait for Chrome to save `gear-inspection-batch-26017.mp4`.

Expand **Ground-truth batch manifest** to see which serials have broken teeth. You’ll compare an inspection result with this list later.

## Configure the Innexis camera

Make sure that the virtual system-on-chip (vSoC) is stopped, then upload the MP4 to your Innexis project.

After uploading the MP4, configure the Innexis camera:

1. In Innexis, under **Device Connections → Audio/Video Inputs**, expand **vsock-camera-0** in **Camera Inputs**.
2. Select **File**.
3. Use **Browse** to choose the uploaded MP4.

    ![Innexis Camera Inputs with vsock-camera-0 expanded, File selected, and Browse beside the video path#center](camera-input.png)

4. Enable repeat playback, select **Save**, and start the instance.

Innexis feeds the video frames into the guest Video4Linux2 (V4L2) device at `/dev/video0`. The inspection application reads from that device as it would from a physical camera.

## Forward the inspection dashboard ports over SSH

In Innexis, open **Networking → Port Mapping**. Note the guest IP address that's shown above the TCP rows. Find the row with target port `22` (SSH) and note its **External Port**, as shown in the following screenshot:

![Port Mapping shows the guest IP above the TCP rows and external port 16324 circled on the row for target port 22#center](external-port.png "Find the external port mapped to SSH")

The screenshot shows external port `16324` mapped to port `22` on the guest. Use the guest IP and external port from your own instance.

### Confirm IP address assignment in vSoC

As in the [introductory Innexis ANA Learning Path](/learning-paths/automotive/innexis_ana_zena), check whether the guest IP from **Port Mapping** appears on `eth0`. Run the following command in a terminal for the Zena dashboard:

```bash
ip -4 addr show dev eth0
```

If `eth0` doesn't have that address assigned, set the `GUEST_IP_FROM_INNEXIS` environment variable with the guest IP from the **Port Mapping** tab:

```bash
export GUEST_IP_FROM_INNEXIS="192.168.122.55"
```

Attach the IP address to the Ethernet interface in the vSoC:

```bash
ip addr add ${GUEST_IP_FROM_INNEXIS}/24 dev eth0
```

### Complete SSH tunnelling setup for the inspection dashboard

Open two host workstation terminals.

In the first terminal, authorize your SSH key. Within 60 seconds, run the tunnel command supplied by Innexis. You might need to add `-i $HOME/.ssh/<YOUR ANA_INNEXIS_SSH_KEY>` to the command. Replace the placeholder with your Innexis SSH key filename.

In the second terminal, set the `PORT_FROM_INNEXIS` environment variable with the external SSH port that you found in the **Port Mapping**:

```bash
export PORT_FROM_INNEXIS=16324
```

Now, give your local host browser access to the inspection dashboard, its controls, and its video preview:

```bash
ssh -N -o ExitOnForwardFailure=yes -p ${PORT_FROM_INNEXIS} \
    -L 8090:127.0.0.1:8090 \
    -L 8091:127.0.0.1:8091 \
    -L 8093:127.0.0.1:8093 root@127.0.0.1
```

Keep both host workstation terminals open. Run the remaining guest commands as root in the Zena dashboard terminal.

## What you've accomplished and what's next

You've now set up the virtual camera to replay the conveyor video. You've prepared SSH tunnels that give your host access to the inspection dashboard.

Next, you'll download the model and its vision projector.
