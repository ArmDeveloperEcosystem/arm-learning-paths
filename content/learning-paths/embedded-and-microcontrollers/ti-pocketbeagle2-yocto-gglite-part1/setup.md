---
title: "Write the image and boot the PocketBeagle 2"
description: Write the PocketBeagle 2 Yocto image to a microSD card, boot the board, and verify SSH access over USB Ethernet.
weight: 4
layout: "learningpathall"
---

## Write the microSD card

After building the Yocto image for the PocketBeagle 2, write the image to the microSD card.

With the microSD card in a card reader that's attached to the host computer, install `bmap-tools` and identify the card:

```bash
sudo apt-get install bmap-tools
lsblk -o NAME,SIZE,MODEL,MOUNTPOINTS
```

The card is the removable disk with the size that you expect. 

In the following example, the 64 GB card is `sda`, and the computer disk is `nvme0n1`:

```output
NAME          SIZE MODEL                  MOUNTPOINTS
sda          59.5G Mass-Storage
├─sda1        512M                        /run/media/user/system-boot
└─sda2         59G
nvme0n1     476.9G KBG5AZNT512G LA KIOXIA
├─nvme0n1p1   260M                        /boot/efi
└─nvme0n1p6  89.9G                        /
```

{{% notice Warning %}}
Writing the image erases the selected device. Replace `/dev/sdX` with the entire microSD device rather than a partition. A card in a built-in slot usually appears as `/dev/mmcblk0` instead. Check its size and model before proceeding.
{{% /notice %}}

Ubuntu often mounts a card automatically. Unmount each partition that shows a mount point, replacing `/dev/sdX1` with the partition:

```bash
sudo umount /dev/sdX1
```

Change to the folder that holds the image and block map, then write the image to the card:

```bash
cd "$HOME/yocto-pocketbeagle2/build/deploy-ti/images/pocketbeagle2"
sudo bmaptool copy --bmap pocketbeagle2-dev-image-pocketbeagle2.rootfs.wic.bmap \
  pocketbeagle2-dev-image-pocketbeagle2.rootfs.wic.xz /dev/sdX
sync
```

The uncompressed image is 21 GiB, so writing takes several minutes. On a 64 GB card in a USB reader, the write took about 14 minutes.

A successful write ends with a line that reports the copying time and speed:

```output
bmaptool: info: block map format version 2.0
bmaptool: info: 5491928 blocks of size 4096 (21.0 GiB), mapped 2792928 blocks (10.7 GiB or 50.9%)
bmaptool: info: copying image 'pocketbeagle2-dev-image-pocketbeagle2.rootfs.wic.xz' to block device '/dev/sda' using bmap file 'pocketbeagle2-dev-image-pocketbeagle2.rootfs.wic.bmap'
bmaptool: info: synchronizing '/dev/sda'
bmaptool: info: copying time: 13m 59.0s, copying speed 13.0 MiB/sec
```

Check that the card now has the two partitions of the image:

```bash
sudo partprobe /dev/sdX
lsblk -o NAME,SIZE,FSTYPE,LABEL /dev/sdX
```

The output is similar to:

```output
NAME    SIZE FSTYPE LABEL
sda    59.5G
├─sda1  128M vfat   boot
└─sda2 20.8G ext4   root
```

## Boot the board and connect over USB Ethernet

Insert the card in the PocketBeagle 2. Connect the USB-C port of the PocketBeagle 2 to the host computer with a data cable. When the board boots, a new USB Ethernet interface appears on the host computer. 

Check for the interface:

```bash
ip -br link
```

A serial console is useful if boot or networking fails. The debug UART (serial port) of the board uses 115200 baud, 8N1. For debug hardware and power requirements, see the [PocketBeagle 2 Quick Start Guide](https://docs.beagleboard.org/boards/pocketbeagle-2/02-quick-start.html).

The image creates interface `pb2usb0` with address `192.168.7.2/24`. Its Dynamic Host Configuration Protocol (DHCP) server, which assigns addresses automatically, offers `192.168.7.1/24` to the host computer.

From the host computer, connect to the board:

```bash
ssh root@192.168.7.2
```

The development image initially permits passwordless root access. On the board, set a password:

```bash
passwd
```

Then, verify the architecture and included tools on the board:

```bash
uname -m
command -v pb2-provision-greengrass
command -v python3
pb2-network-status
```

Confirm that `uname -m` prints `aarch64` and that both `command -v` commands print a path. This image includes `debug-tweaks`, a Yocto debug feature that allows passwordless root login. Use this image only on a controlled development network. A production image needs configured accounts and removal of that feature.

## (Optional) Recover USB connectivity

Use the following steps if the host computer can't reach the board at `192.168.7.2`. The steps are also applicable if, during or after setting up internet sharing, the USB interface shows `linkdown`.

A host route ending in `linkdown` indicates that the link isn't operational, even if the host computer has `192.168.7.1` assigned. Changing DNS settings won't restore the USB carrier. Keep the working upstream connection of the host computer unchanged.

From the serial console of the board, inspect the interface and services:

```bash
ip -br link show dev pb2usb0
ip -4 address show dev pb2usb0
systemctl status pb2-usb-gadget.service systemd-networkd.service sshd.service
journalctl -b -u pb2-usb-gadget.service -u systemd-networkd.service --no-pager -n 80
```

If `pb2usb0` exists but is administratively down, bring it up:

```bash
ip link set dev pb2usb0 up
```

On the host computer, identify the USB Ethernet interface. Replace `YOUR_USB_INTERFACE` with its actual name, then check carrier and reachability:

```bash
ip -br link
export PB2_USB_IF=YOUR_USB_INTERFACE
cat "/sys/class/net/$PB2_USB_IF/carrier"
ping -c 3 192.168.7.2
```

If you already configured the `pb2-usb-share` profile, reactivate it:

```bash
sudo nmcli connection up pb2-usb-share ifname "$PB2_USB_IF"
``` 
Then, check carrier again.

If carrier remains `0`, inspect the gadget service and USB enumeration before continuing. Reconnect the data cable and identify the interface again if it re-enumerates. Restart `pb2-usb-gadget.service` only from a separate debug UART. That restart disconnects both USB Ethernet and the USB serial console.

If carrier is `1` but ping still fails, confirm that the board still has `192.168.7.2/24`. Inspect `ip neigh show dev "$PB2_USB_IF"` on the host computer, and check the networkd logs of the board. After the host computer can reach the board over USB, return to the step that failed.

## What you've accomplished and what's next

You've written the Yocto image to a microSD card, booted the PocketBeagle 2, and connected to it over USB Ethernet.

Next, you'll give the board outbound internet access so that it can reach AWS for Greengrass provisioning.
