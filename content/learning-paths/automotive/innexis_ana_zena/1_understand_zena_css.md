---
title: Understand the Zena CSS virtual platform in Siemens Innexis ANA
description: Identify the Zena CSS virtual hardware and boot consoles in Siemens Innexis ANA before creating a virtual platform.
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Siemens Innexis Architecture Native Acceleration

You'll create an Arm Zena CSS virtual platform in Siemens Innexis ANA and boot its Linux guest. You'll then verify console and SSH access and exchange a file with the guest.

[Siemens Innexis Architecture Native Acceleration (ANA)](https://resources.sw.siemens.com/en-US/fact-sheet-innexis-ana/) is a virtual system-on-chip (vSoC) platform. It allows engineering teams to develop, debug, and test embedded software before physical chips or boards are available. Innexis ANA provides configurable virtual hardware — including processors, memory, and peripherals — and runs software natively on Arm-based servers. It delivers substantially faster execution than traditional instruction-set simulation. 

The [Innexis ANA cloud service on AWS Marketplace](https://aws.amazon.com/marketplace/pp/prodview-o5nb3mu4upsc4) offers browser-based access, scalable computing resources, and APIs for automated testing. This allows distributed teams to collaborate on operating systems, drivers, middleware, and applications.

The core benefit of Innexis ANA is earlier software readiness. Teams can use the platform to perform the following tasks:

- Identify integration issues sooner.
- Reduce dependence on physical prototypes.
- Shorten development cycles for software-defined vehicles and other complex embedded products.

## Zena CSS virtual platform in Innexis ANA

In [Innexis ANA](https://www.siemens.com/en-gb/products/ic/hav/innexis/architecture-native-acceleration/), a chamber provides the environment in which you can create and run a virtual platform. The Arm-Zena-CSS vSoC describes the virtual hardware. The [Arm-Zena-CSS Edge Workload Abstraction and Orchestration Layer (EWAOL) Software Stack](https://arm-zena-css.docs.arm.com/en/v2.2/overview.html) supplies the software images that are used to boot it.

The Learning Path was validated using Siemens Innexis ANA 2026.2. ANA menus, supplied assets, and software behavior might change in later releases. Use the ANA User Guide that matches your chamber version if the UI differs from the Learning Path.

Zena CSS has more than one processing area. You'll inspect the following consoles after starting the virtual platform:

| Console in ANA | What to look for |
| --- | --- |
| Runtime Security Engine (RSE) | Firmware messages associated with the Root of Security for the system. |
| Safety Island | System Control Processor (SCP) firmware messages from the Safety Island. |
| Primary Compute Secure | Secure-world and boot-stage messages for the primary-compute system. |
| Primary Compute | EWAOL Linux boot messages and the login prompt. |

The firmware consoles help you see how the virtual system reaches Linux. 

The RSE starts the boot process on a Cortex-M55. It prepares firmware for the Cortex-R82AE Safety Island and the Primary Compute. SCP firmware on the Safety Island then powers on the Primary Compute.

Trusted Firmware-A (TF-A) and OP-TEE run in the Primary Compute secure world. U-Boot and systemd-boot lead to Linux in the normal world. The two Primary Compute console views show software running on the same Cortex-A720AE cores, not two separate groups of CPUs. For the reference software flow, see the [Arm Zena CSS boot process](https://arm-zena-css.docs.arm.com/en/latest/design/boot_process.html).

For this Learning Path, your first working result is the EWAOL Linux login prompt on the primary-compute console. You'll then inspect the guest from its shell. You don't need to change firmware or rebuild the software stack.

{{% notice Note %}}
Before continuing, locate **Arm-Zena-CSS** and its **EWAOL Software Stack** in your chamber. If either is absent, ask the chamber administrator which Zena assets are available.
{{% /notice %}}

## What you've learned and what's next

You've learned about the Zena CSS boot flow and the Innexis ANA consoles that you'll inspect.

Next, you'll create and start a Zena CSS virtual platform.
