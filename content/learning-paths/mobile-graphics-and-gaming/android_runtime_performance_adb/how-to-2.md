---
title: Wirelessly connect to an Android device
description: Pair your macOS host with an Android device over wireless adb and verify the connection before collecting measurements.
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Enable wireless debugging

Android Debug Bridge (`adb`) lets you communicate with an Android device over USB or Wi-Fi. You’ll use `adb` to deploy applications and collect telemetry from the device. An advantage of wireless connection is that it avoids USB charging, which can distort power measurements during performance monitoring.

Before connecting your Android device, disable mDNS auto-connect on the host. This prevents `adb` from creating duplicate wireless connections:
```bash
export ADB_MDNS_AUTO_CONNECT=0
adb kill-server
adb start-server
```

On the target device, navigate to **Developer options** and enable **Wireless debugging**.

![Screenshot of the Developer options page with highlighted Wireless debugging enable switch#center](wireless_debug_enable.png "Wireless debugging option in Developer options")

{{% notice Note %}}
Use the search bar in the Settings application to find the **Developer options** page.
If **Developer options** isn’t available, enable [developer mode](https://developer.android.com/studio/debug/dev-options).
{{% /notice %}}

After you enable wireless debugging, the device will request to connect to a Wi-Fi network if it isn't already connected. Connect the device to the same Wi-Fi network as your host machine.

When the Wi-Fi connection is established, you can pair your host machine. Select **Pair device with pairing code**:
![Screenshot of device pairing pop-up with highlighted Connection and Pairing IP addresses#center](device_pair_popup_blurred.png "Device pairing pop-up")

 Note the pairing IP address, pairing port, and pairing code shown on the device, then pair:

```bash { output_lines = "2-3" }
adb pair PAIRING_IP_ADDRESS:PAIRING_PORT
Enter pairing code: PAIRING_CODE
Successfully paired to PAIRING_IP_ADDRESS:PAIRING_PORT [guid=<device GUID>]
```
{{% notice Note %}}
VPNs can cause connection issues with wireless pairing. Ensure that both devices have direct peer-to-peer network access.
{{% /notice %}}

## Connect to the target device

Return to the main **Wireless debugging** screen and note the IP address and port shown there. The connection port is usually different from the pairing port. 

Connect to the target device by using the connection address:

```bash { output_lines = "2" }
adb connect DEVICE_IP_ADDRESS:CONNECTION_PORT
connected to DEVICE_IP_ADDRESS:CONNECTION_PORT
```
Successful connection is indicated by the device IP, followed by an expected `device` state. 

Verify the connection:

```bash { output_lines = "2-3" }
adb devices
List of devices attached
DEVICE_IP_ADDRESS:CONNECTION_PORT    device
```

## What you've accomplished and what's next

You've established and verified a wireless connection to an Android device by using Android Debug Bridge.

Next, you'll install a modified reference application and a LiteRT-LM model over this wireless connection.
