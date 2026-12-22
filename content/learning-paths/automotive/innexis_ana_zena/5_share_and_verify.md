---
title: Share a file with the Zena CSS guest
description: Exchange files between the ANA workspace and Zena CSS Linux guest, verify the contents, and stop the virtual platform.
weight: 6

### FIXED, DO NOT MODIFY
layout: learningpathall
---
## Prepare a known test file

Before starting the virtual platform, you configured **Lab Manager > Software > Host Access** and set **Host Filesystem - Guest Mount ID** to **share**. The **Access Path** points to a folder in the Architecture Native Acceleration (ANA) project workspace. ANA disables **Browse** while the virtual platform is running, so set **Host Access** before the first start.

You'll use that 9p share to exchange a small file between the ANA workspace and the Linux guest. 

On your local computer, create a text file named `lp1-check.txt` containing the following line:

```text
ANA Zena LP1 file exchange
```

In the Web IDE Explorer, perform the following steps:

1. Right-click the folder selected as **Access Path**.
2. Choose **Upload Files...**.
3. Select **lp1-check.txt** from your local computer.

Confirm that the file appears in that ANA workspace folder. The Host Access folder selector browses the ANA workspace.

## Mount the share in Linux

Run the following commands in the primary-compute Linux console:

```bash
mkdir -p /mnt/ana-share
mount -t 9p -o trans=virtio share /mnt/ana-share
mount | grep ' /mnt/ana-share '
cat /mnt/ana-share/lp1-check.txt
```

The expected output of the `cat` command is `ANA Zena LP1 file exchange`.

{{% notice Note %}}
In the ANA 2026.2 environment that was used to test the Learning Path, `ls -l /mnt/ana-share` displayed the filenames. However, the command also returned `Protocol error` and exit status `2`.

```output
ls: reading directory '/mnt/ana-share': Protocol error
```

The directory listing failed, although the known file remained readable. Verify the file with `cat`.
{{% /notice %}}

Check the exact contents of the file:

```bash
grep -Fx 'ANA Zena LP1 file exchange' /mnt/ana-share/lp1-check.txt && echo 'File check passed'
```

The tested guest printed `File check passed`. This confirms that the guest can read the selected file.

Create a second small file from the guest and inspect it in the ANA workspace:

```bash
printf 'Zena guest wrote this file\n' > /mnt/ana-share/lp1-return.txt
cat /mnt/ana-share/lp1-return.txt
```

In the Web IDE Explorer, perform the following steps:

1. Confirm that `lp1-return.txt` appears in the shared folder.
2. Right-click the file and choose **Download**. 
3. Open the downloaded file on your local computer and confirm that it contains `Zena guest wrote this file`. 

The tested Zena share supported this guest-to-workspace write.

![ANA Web IDE Explorer showing the shared folder and file written by the Zena guest#center](ana_share_folder.png "Verify the guest-written file in ANA")

If the file doesn't appear, check that the Web IDE shared the folder containing **lp1-check.txt**. Also confirm that the mount ID is **share**. If an individual file operation fails transiently, retry that operation once and record the error if it repeats.

## Stop and check the virtual platform

Before stopping, save the following information on your local computer:

- Boot marker
- Guest environment output
- SSH check
- File checks
- Any permitted screenshots

To stop the virtual platform, complete the following steps:

1. Return to **Lab Manager**. 
2. Select this virtual platform.
3. Select **Stop**. 

Confirm that its state changes from running to stopped. Keep the project so that you can use it for other Learning Paths.

For a persistence check, start the same project again. In the tested run, the shared folder and files remained in the ANA workspace. However, Linux needed the 9p mount command again after the virtual platform restarted.

Remount the share and read `lp1-check.txt` to confirm that it's still available. Stop the virtual platform again when you finish this check.

## What you've accomplished

You now have a recorded Linux boot and guest environment details. You also have a successful SSH connection, a verified file round trip, and a stopped virtual platform. These results establish a boot and guest-access baseline on this virtual platform.

You can use the saved boot, connection, and file checks as a baseline to [run CPU inference on Arm Zena CSS](/learning-paths/automotive/innexis_zena_llamacpp/). You can also use the Zena CSS project that you created in this Learning Path for [visual inspection with a virtual camera](/learning-paths/automotive/visual-inspection-with-siemens-ana/).
