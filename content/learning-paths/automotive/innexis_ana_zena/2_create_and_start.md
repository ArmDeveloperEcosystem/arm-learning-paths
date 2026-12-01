---
title: Create and start a Zena CSS virtual platform
description: Create a Zena CSS project in Siemens Innexis ANA, configure Host Access, and boot the guest to a Linux login prompt.
weight: 3

### FIXED, DO NOT MODIFY
layout: learningpathall
---
## Create a new virtual-platform project

Use the Architecture Native Acceleration (ANA) Web IDE to create a new virtual-platform project. You'll use the supplied Edge Workload Abstraction and Orchestration Layer (EWAOL) images. You therefore don't need to build software before the first boot.

To create the project:

1. Sign in to the ANA chamber that's provided by your administrator and open the **Web IDE**.
2. Start the **Create a New Virtual Platform Project** workflow as described in your Innexis ANA User Guide.
3. For **Name**, enter a recognizable name for the project.
4. Specify the virtual system-on-chip (vSoC). For **vSoC**, select **Arm-Zena-CSS**.
5. For **Software**, select **Reference** and **Arm-Zena-CSS EWAOL Software Stack**.
6. Finish the creation workflow. Record any configuration option that you change from its default.

![ANA project form with Arm-Zena-CSS and its EWAOL software stack selected#center](create_zena_project.png "Create a Zena CSS virtual platform project")

The new project appears in the Web IDE with a Zena CSS virtual platform and its selected EWAOL software. Verify both selections before starting. 

![Zena CSS project and virtual SoC configuration in the ANA Web IDE#center](project_conf.png "Zena CSS project configuration")

{{% notice Note %}}
If the project workflow offers a different Zena or EWAOL variant, record its full name. Check with the chamber administrator before continuing. The prebuilt software needs to match the chamber host and vSoC configuration.
{{% /notice %}}

## Configure Host Access before starting

Set up the folder for file-sharing while the virtual platform is stopped. ANA disables **Host Filesystem - Access Path** and **Browse** while a virtual platform is running.

1. In the Web IDE **Explorer**, create a folder in your new project for the shared files, such as **test_folder**. The **New Folder** control is in the **WORKSPACE** section.
2. Open **Lab Manager**, select the new virtual platform, and expand **Software > Host Access**.
3. Next to **Host Filesystem - Access Path**, select **Browse**. The directory selector shows the ANA project workspace. Select the shared folder in your project.
4. Set **Host Filesystem - Guest Mount ID** to **share**, then select **Save**.

Confirm that **Access Path** shows the selected project folder and the **Guest Mount ID** is **share** before selecting **Start**. You'll use this folder and mount ID for file sharing.

![ANA Host Access settings with a project folder and guest mount ID share#center](ana_host_access.png "Configure Host Access before starting")

## Start the virtual platform

To start the virtual platform:

1. Open **Lab Manager** from the Web IDE.
2. Select the virtual platform that you created.
3. Select **Start**.
4. Open the **Serial Console** view and select the primary-compute console.

![ANA Lab Manager showing a stopped virtual platform and its Start button#center](ana_lab_manager_start.png "Start the Zena CSS virtual platform")

Lab Manager shows that the selected virtual platform is starting or running. The primary-compute console begins displaying boot messages. Boot might take time. Wait for a Linux login prompt before treating it as complete.

![Primary Compute serial console at the EWAOL Linux login prompt#center](primary_compute_console.png "EWAOL Linux login prompt")


{{% notice Note %}}
If the virtual platform stops before reaching a login prompt, record its Lab Manager state. Also note the last visible console messages. After recording those values, retry. Check the selected vSoC, software stack, and chamber compatibility.
{{% /notice %}}


## Record the starting configuration

Keep a short record of the following settings:

- ANA release
- Chamber host type
- Project name
- vSoC selection
- Software-stack name

Also note any memory setting that you changed.

## What you've accomplished and what's next

You've started a new Zena CSS virtual platform in Innexis ANA. 

Next, you'll follow the boot sequence across the ANA consoles and inspect the Linux guest.
