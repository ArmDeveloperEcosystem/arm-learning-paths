---
title: "Share files between ChromeOS and Ubuntu containers"
description: "Access ChromeOS folders and Google Drive directories inside your Ubuntu Distrobox container without manual bind mounts."
weight: 3
layout: "learningpathall"
---

## File sharing with Baguette and Distrobox

Chromebooks offer straightforward file sharing between ChromeOS and the Linux development environment. With Baguette and Distrobox, shared directories work inside your Ubuntu container automatically without manual device mounts or file copy commands.

Key capabilities include:

- Automatic container integration: Distrobox shares your Debian host home directory (`~/`) and host mount points such as `/mnt/chromeos/` directly with the Ubuntu container.
- Selective folder sharing: Share specific folders (not individual files) from the ChromeOS Files app by right-selecting a folder and choosing **Share with Linux**.
- Two-way access: Files created in your home directory inside the Ubuntu container appear immediately in the **Linux files** section of the ChromeOS Files app.
- Sandboxed security: Only folders you explicitly share with Linux are exposed under `/mnt/chromeos/`, keeping the rest of your ChromeOS storage isolated.
- Centralized management: Review or revoke shared folder permissions anytime from ChromeOS Linux settings.

## Share ChromeOS directories

To access ChromeOS folders from inside your Ubuntu container, open the ChromeOS **Files** app, right-select a directory such as **Downloads**, and select **Share with Linux**.

Shared local directories appear under `/mnt/chromeos/shared/MyFiles/` on both the Debian host and inside your Ubuntu container. From inside your Ubuntu container shell, list your shared **Downloads** folder:

```bash
ls /mnt/chromeos/shared/MyFiles/Downloads/
```

## Share Google Drive directories

You can share Google Drive directories the same way. In the ChromeOS **Files** app, navigate to **Google Drive**, right-select a folder, and choose **Share with Linux**.

Shared Google Drive folders appear under `/mnt/chromeos/shared/GoogleDrive/MyDrive/`. For example, after sharing an `AndroidAssets` folder, inspect its contents from Ubuntu:

```bash
ls /mnt/chromeos/shared/GoogleDrive/MyDrive/AndroidAssets
```

Your shared folders appear in **Linux settings** under **Manage shared folders**:

![ChromeOS Manage shared folders screen listing the Downloads and Google Drive AndroidAssets folders shared with Linux#center](_images/shared-folders.png "Shared folders in ChromeOS Linux settings")

## Verify two-way file access

Because Distrobox shares your host home directory (`~/`) directly with Ubuntu, you can exchange files with ChromeOS without extra copy steps.

From inside the Ubuntu container, create a test file in your home directory:

```bash
echo "Hello from Ubuntu on Baguette" > ~/test-share.txt
ls -l ~/test-share.txt
```

Open the ChromeOS **Files** app and select **Linux files**. You'll see `test-share.txt` listed immediately and can open, copy, or move it to any ChromeOS folder.

Remove the test file when you're finished verifying:

```bash
rm ~/test-share.txt
```

## What you've accomplished

You shared ChromeOS and Google Drive directories with Linux and verified two-way file access inside your Ubuntu Distrobox container. Next, you'll run Linux desktop applications and export them directly to the ChromeOS app launcher.
