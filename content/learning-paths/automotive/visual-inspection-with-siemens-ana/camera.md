---
title: Generate the conveyor video and connect the camera
description: Generate a conveyor video, connect it to the Innexis virtual camera, and forward the inspection dashboard ports over SSH.
weight: 2
layout: learningpathall
---

## Generate your camera input

On your **host workstation**, download [simulator.html from the example repository](https://gitlab.arm.com/learning-code-examples/code-examples/-/blob/main/learning-paths/automotive/visual-inspection-with-siemens-ana/samples/simulator.html) using GitLab’s **Download** button. The simulator generates a video of gears moving along a manufacturing line, each engraved with a serial number and a batch number. Broken teeth are the only defect in this example.

Open the downloaded file in desktop Chrome. Keep the default settings for this run: first batch number `26017`, 16 gears in total, and two gears with broken teeth.

Select **Start run** to preview the conveyor. Look for missing or shortened teeth as the gears pass.

![Conveyor showing gears engraved with a serial number and batch number. Gear SG-1JRIA from batch 26017 has broken teeth, the single failure mode in this example.#center](gear-simulator.png "The first two gears have intact teeth. Gear SG-1JRIA from batch 26017 has jagged gaps around its rim where teeth have broken off.")

Select **Reset**, then **Download MP4**. Wait for Chrome to save `gear-inspection-batch-26017.mp4`. Expand **Ground-truth batch manifest** to see which serials have broken teeth. You’ll compare an inspection result with this list later.

## Configure the Innexis camera

Make sure the virtual system-on-chip (vSoC) is stopped, then upload the MP4 to your Innexis project. Under **Device Connections → Audio/Video Inputs**, expand **vsock-camera-0** in **Camera Inputs**. Select **File** and use **Browse** to choose the uploaded MP4.

![Innexis Camera Inputs with vsock-camera-0 expanded, File selected, and Browse beside the video path#center](camera-input.png)

Enable repeat playback, select **Save**, and start the instance. Innexis feeds the video frames into the guest’s Video4Linux2 (V4L2) device at `/dev/video0`. The inspection application reads from that device as it would from a physical camera.

## Forward the inspection dashboard ports over SSH

In Innexis, open **Networking → Port Mapping**. Note the guest IP address shown above the TCP rows. Find the row with target port `22` (SSH) and note its **External Port**. The screenshot shows external port `16324` mapped to port `22` on the guest. Use the guest IP and external port from your own instance.

![Port Mapping shows the guest IP above the TCP rows and external port 16324 circled on the row for target port 22#center](external-port.png "Find the external port mapped to SSH")

### Confirm IP address assignment in vSoC

As in the [introductory Innexis ANA Learning Path](/learning-paths/automotive/innexis_ana_zena), check whether the guest IP from **Port Mapping** appears on `eth0`. Run this command in the **Zena dashboard terminal**.

```bash
ip -4 addr show dev eth0
```

If `eth0` doesn't have that address assigned, set the `GUEST_IP_FROM_INNEXIS` environment variable with the guest IP from the **Port Mapping** tab that was found above:

```bash
export GUEST_IP_FROM_INNEXIS="192.168.122.55"
```

Now run the following command to attach the IP address to the ethernet interface in the vSoC:

```bash
ip addr add ${GUEST_IP_FROM_INNEXIS}/24 dev eth0
```

### Complete SSH tunnelling setup for the inspection dashboard

In **host workstation terminal 1**, run the tunnel command provided by Innexis. You must first authorize your SSH key there, then, within 60 seconds run the tunnel command supplied by Innexis. Additionally, that command may likely require an additional `-i $HOME/.ssh/<YOUR ANA_INNEXIS_SSH_KEY>` argument that includes the name of the file representing your apriori setup SSH key for Innexis. 

In **host workstation terminal 2**, set the `PORT_FROM_INNEXIS` environment variable with the external SSH port found in the **port Mapping** from above:

```bash
export PORT_FROM_INNEXIS=16324
```

Now, run this port forwarding command to give your **local host browser** access to the inspection dashboard, its controls, and its video preview:

```bash
ssh -N -o ExitOnForwardFailure=yes -p ${PORT_FROM_INNEXIS} \
    -L 8090:127.0.0.1:8090 \
    -L 8091:127.0.0.1:8091 \
    -L 8093:127.0.0.1:8093 root@127.0.0.1
```

Keep **both** host workstation terminals open. Run the remaining guest commands as root in the **Zena dashboard terminal**.

The virtual camera is set up to replay the conveyor video, and the SSH tunnels give your host access to the inspection dashboard. Next, download the model and its vision projector.
