---
title: Prepare the Arm AGI CPU system
description: Confirm the Arm architecture and capture the hardware and operating system configuration used for benchmarking.
weight: 3
layout: learningpathall
---

## Prepare the Arm AGI CPU system

Connect to your Arm AGI system over SSH. Run this command to check the architecture reported by Ubuntu.

```bash
uname -m
```

The expected output for a 64-bit Arm system is shown below.

```output
aarch64
```

Create a workspace for SQL files and benchmark results:

```bash
mkdir -p ~/clickhouse-agent-lab/sql ~/clickhouse-agent-lab/results
cd ~/clickhouse-agent-lab
```

Capture the UTC time, kernel, CPU topology, virtualization type, memory, block devices, and available storage:

```bash
{
  date --utc
  uname -a
  lscpu
  systemd-detect-virt
  free -h
  lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
  df -hT
} | tee results/agi-system-info.txt
```

The output varies with your AGI configuration. Confirm that `lscpu` reports `aarch64` and that the intended data volume has enough free space.

Install the utilities used by the installation and benchmark pages:

```bash
sudo apt-get update
sudo apt-get install -y apt-transport-https ca-certificates curl git gnupg time
```

### Record CPU and storage controls

Do not change CPU count, CPU affinity, memory allocation, storage, or virtualization settings between benchmark runs. If you intentionally change one variable, create a new results directory and describe that change in your report.

The agent workload fits comfortably on a modest development system. The full ClickBench run downloads and loads a much larger dataset. ClickBench commonly uses a 500 GB benchmark volume, so check capacity before starting that page.

## What you've accomplished

You verified that the AGI system runs `aarch64`, installed the required utilities, and saved its hardware configuration. Next, you will install ClickHouse from its official package repository.
