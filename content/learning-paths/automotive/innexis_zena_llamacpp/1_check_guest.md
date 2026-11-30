---
title: Set up the environment for LLM inference
description: Check the Zena CSS Linux guest architecture, tools, and storage before building a CPU workload.
weight: 2

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Check the Zena CSS Linux guest

Start from the Linux console or SSH shell that you prepared for the [prerequisite Siemens Innexis Architecture Native Acceleration (ANA) Learning Path](/learning-paths/automotive/innexis_ana_zena/). Check this guest before downloading source code or a model. The required tools and free space depend on the Edge Workload Abstraction and Orchestration Layer (EWAOL) image and chamber configuration.

### Record the environment

Run the following commands in the primary compute Linux guest:

```bash
cat /etc/os-release; uname -m; uname -r; cat /sys/devices/system/cpu/online; grep -E '^(MemTotal|MemAvailable):' /proc/meminfo; df -h /
```

The guest reports an arm64 architecture, commonly `aarch64`, and its own CPU, memory, and root-filesystem values.

The output is similar to:

```output
ID=ewaol
NAME="Edge Workload Abstraction and Orchestration Layer"
VERSION="v2.1.0 (styhead)"
VERSION_ID=v2.1.0
VERSION_CODENAME="styhead"
PRETTY_NAME="Edge Workload Abstraction and Orchestration Layer v2.1.0 (styhead)"
CPE_NAME="cpe:/o:openembedded:ewaol:v2.1.0"
aarch64
6.6.54-yocto-standard
0-15
MemTotal:        8120232 kB
MemAvailable:    7856280 kB
Filesystem      Size  Used Avail Use% Mounted on
/dev/root        28G  1.3G   25G   5% /
```

The setup was tested with ANA 2026.02 on a g4 chamber. The Zena virtual platform CPU and memory settings weren't changed. ANA Lab Manager showed **Simulation CPUs: 4**. 

The Linux output shows 16 online CPUs and approximately 8 GB of usable guest memory of the EWAOL image. Use the Linux output for guest-visible CPUs. Don't read the ANA simulation setting as a Linux core count. 

### Check build and transfer tools

Identify the tools that are available in this guest:

```bash
for tool in git cmake make gcc g++ wget sha256sum tar; do
    command -v "$tool" || printf 'Missing: %s\n' "$tool"
done
```

The output is similar to:

```output
/usr/bin/git
Missing: cmake
/usr/bin/make
/usr/bin/gcc
/usr/bin/g++
/usr/bin/wget
/usr/bin/sha256sum
/usr/bin/tar
```
If a tool is missing, note that it's missing before proceeding. 

{{% notice Note %}}
Don't install a package from an unrelated Linux distribution into the EWAOL image.
{{% /notice %}}

## Create the work directory 

Use one directory under `/root` for the source, build, model, and results:

```bash
LP2_WORK_DIR=/root/zena-llamacpp
mkdir -p "$LP2_WORK_DIR"
```

This directory was used for the source, build, model, and result archive while testing. The root filesystem had 25 GB available before these files were created.

If your guest has less available space, choose a directory on a filesystem with enough capacity. Keep this shell open so that `LP2_WORK_DIR` remains set.

{{% notice Note %}}
The ANA **Auto Shutdown** duration is configurable. Check the selected duration in Lab Manager before starting the build. Plan to save your work before the virtual platform stops.
{{% /notice %}}

## What you've accomplished and what's next

You've identified the Linux guest and set a work directory for the workload. 

Next, you'll build llama.cpp using the tools that are available in this image.
