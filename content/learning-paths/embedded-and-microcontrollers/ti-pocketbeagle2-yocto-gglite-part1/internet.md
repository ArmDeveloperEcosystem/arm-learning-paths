---
title: "Connect the PocketBeagle 2 to the internet"
description: Give PocketBeagle 2 outbound internet access and verify routing, DNS, HTTPS, and the clock before Greengrass provisioning.
weight: 5
layout: "learningpathall"
---

## Provide outbound internet access

USB SSH access doesn't give the board Internet access. You can use a USB Ethernet adapter on a USB port that's provided by a cape, an expansion board for the PocketBeagle 2. Alternatively, you can use internet sharing from the host computer. For an adapter, the image uses DHCP on conventional ethernet interfaces. Check `ip -br address`, `ip route`, and `resolvectl status` on the board.

### Share the host computer connection

Internet sharing lets the board reach AWS through the connection of the host computer. Use a serial console for this change so that you can recover if SSH disconnects. The image includes a USB serial console. A separate debug UART stays available even if you restart the USB gadget service. The service provides the USB network and serial ports of the board.

First, confirm that the host computer can reach the board over USB.

On the host computer, identify the USB Ethernet interface and check its carrier. The carrier shows whether the USB link is up. Replace `YOUR_USB_INTERFACE` with its actual name, such as `enx060cae3c4bd8`:

```bash
export PB2_USB_IF=YOUR_USB_INTERFACE
ip -br link show dev "$PB2_USB_IF"
cat "/sys/class/net/$PB2_USB_IF/carrier"
```

Expect `LOWER_UP` in the link flags and `1` as the carrier value. An interface can be administratively `UP` even when its route still shows `linkdown`. In that state, restore the USB link before configuring IP routing or DNS lookups. For more information, see [Recover USB connectivity](/learning-paths/embedded-and-microcontrollers/ti-pocketbeagle2-yocto-gglite-part1/setup/#optional-recover-usb-connectivity).

On the board as root, keep the bundled static address `192.168.7.2/24` and disable its DHCP server. Set the `192.168.7.1` address of the host computer as the gateway and DNS forwarder:

```bash
mkdir -p /etc/systemd/network/20-pb2-usb.network.d
cat > /etc/systemd/network/20-pb2-usb.network.d/50-host-internet.conf <<'EOF'
[Network]
DHCP=no
DHCPServer=no
DNS=192.168.7.1

[Route]
Destination=0.0.0.0/0
Gateway=192.168.7.1
Metric=200
EOF
networkctl reload
networkctl reconfigure pb2usb0
ip link set dev pb2usb0 up
ip -4 address show dev pb2usb0
```

Confirm that `192.168.7.2/24` remains assigned. The static address comes from the bundled `20-pb2-usb.network`. Don't replace that main file or enable a DHCP client for this setup.

On the host computer, check if the shared profile already exists: 

```bash
nmcli connection show pb2-usb-share
```

If NetworkManager reports an unknown connection, create it:

```bash
sudo nmcli connection add type ethernet ifname "$PB2_USB_IF" con-name pb2-usb-share
```

Configure and activate the profile on the USB interface:

```bash
sudo nmcli connection modify pb2-usb-share \
  connection.interface-name "$PB2_USB_IF" \
  ipv4.method shared ipv4.addresses 192.168.7.1/24 \
  ipv4.never-default yes ipv6.method disabled
sudo nmcli connection up pb2-usb-share ifname "$PB2_USB_IF"
ip -br link show dev "$PB2_USB_IF"
ping -c 3 192.168.7.2
ssh root@192.168.7.2
```

Ensure that the USB route doesn't show `linkdown`. The host computer keeps its existing upstream default route. The NetworkManager [shared IPv4 mode](https://www.networkmanager.dev/docs/api/1.46.2/nm-settings-nmcli.html) provides sharing to the board. If a previous automatic profile takes over the same interface, reactivate `pb2-usb-share` rather than creating another profile.

### Update `/etc/resolv.conf`

To make sure that the board can resolve names such as `amazontrust.com`, add a public DNS server. In an SSH session or on the UART console, edit `/etc/resolv.conf` on the board and add the following line:

```text
nameserver 8.8.8.8
```

Save the file.

### Verify outbound access

On the board, verify routing, DNS, time, and HTTPS:

```bash
ip route
timedatectl status
ping -c 3 google.com
curl -I https://www.amazontrust.com/repository/AmazonRootCA1.pem
```

Each command should show the following:

| Command | Expected result |
| --- | --- |
| `ip route` | A default route, which points to `192.168.7.1` with internet sharing |
| `timedatectl status` | The correct date and time, in UTC |
| `ping -c 3 google.com` | Three replies and no packet loss |
| `curl -I …` | An HTTP response with status 200 |

The board needs outbound HTTPS and MQTT connectivity to AWS IoT. MQTT is the messaging protocol that AWS IoT uses. No inbound Internet port forwarding is required.

### Check the clock

Certificate validation fails when the board clock is wrong, so correct the clock before provisioning. In either the SSH session or the UART console session on the board, enable time synchronization:

```bash
timedatectl set-ntp true
```

Confirm that the time is correct:

```bash
date
```

The image usually defaults to the UTC time zone.

## What you've accomplished and what's next

You've now set up outbound internet access and a working DNS configuration for the PocketBeagle 2. The board now has the correct time for certificate validation.

Next, you'll create a unique AWS identity for the board and initialize Greengrass nucleus lite.
