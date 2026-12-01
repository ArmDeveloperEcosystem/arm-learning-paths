---
title: "Run and export Linux desktop applications"
description: "Launch Linux graphical applications from your Ubuntu container and export them to the ChromeOS app launcher with Distrobox."
weight: 4
layout: "learningpathall"
---

## Use Linux GUI apps on ChromeOS

With Baguette and Distrobox, Linux graphical user interface (GUI) applications work out of the box. Distrobox automatically forwards your Baguette host's Wayland and X11 sockets into the Ubuntu container, so you don't need to build Sommelier from source or configure custom systemd services.

You can also export GUI applications from Ubuntu so they appear in the ChromeOS launcher alongside other installed apps.

## Install and launch a GUI application

Make sure you're inside your Ubuntu container (`distrobox enter u26`), then install a lightweight test application such as Terminator:

```bash
sudo apt update && sudo apt install -y terminator
```

Launch Terminator from the Ubuntu shell:

```bash
terminator &
```

A new Terminator window opens directly on your ChromeOS desktop.

## Export applications to the ChromeOS launcher

Launching GUI apps from a terminal works well for quick tests, and Distrobox also lets you integrate Ubuntu apps directly into the ChromeOS launcher.

From inside your Ubuntu container, export Terminator to the host desktop environment:

```bash
distrobox-export --app terminator
```

The output is similar to:

```output
Application terminator successfully exported.
OK!
terminator will appear in your applications list in a few seconds.
```

Open the ChromeOS app launcher and look in the **Linux apps** folder. You can now launch Terminator directly from the ChromeOS desktop without opening a terminal shell first.

To remove an exported application entry from the ChromeOS launcher later, run the export command with `--delete`:

```bash
distrobox-export --app terminator --delete
```

## What you've accomplished

You launched a Linux GUI application from Ubuntu using automatic Wayland and X11 forwarding and exported it to the ChromeOS app launcher with `distrobox-export`. Next, you'll learn how to manage Distrobox containers, configure Podman registries, and clean up container images.
