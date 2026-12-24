---
title: Prepare the Arm server
description: Check the Arm architecture and page size, then add the official Redis package repository to your server.
weight: 3
layout: learningpathall
---

## Verify the server requirements

Log in to your Arm server and check the CPU architecture, package architecture, kernel page size, and Ubuntu version:

```bash
uname -m
dpkg --print-architecture
getconf PAGESIZE
. /etc/os-release && echo "$PRETTY_NAME"
```

The output is similar to:

```output
aarch64
arm64
4096
Ubuntu 26.04.1 LTS
```

Linux identifies the 64-bit Arm architecture as `aarch64`, while Ubuntu uses `arm64` for its packages. The third line shows the kernel page size in bytes. The fourth line shows the Ubuntu version.

{{% notice Note %}}
The Redis packages that are used for this Learning Path require a kernel with 4 KB pages. Verify that `getconf PAGESIZE` returns `4096`. If it returns `65536`, the memory allocator fails with `Unsupported system page size`. Boot a kernel with 4 KB pages or choose another server.
{{% /notice %}}

## Add the Redis package repository

Use the official Redis package repository to install Redis 8 with the Redis Search and JSON modules.

On your server, install the required tools, download the signing key, and add the Redis repository:

```bash
sudo apt-get update
sudo apt-get install -y lsb-release curl gpg
curl -fsSL https://packages.redis.io/keys/deb | sudo gpg --dearmor --yes -o /usr/share/keyrings/redis-archive-keyring.gpg
sudo chmod 644 /usr/share/keyrings/redis-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/redis-archive-keyring.gpg] https://packages.redis.io/deb $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/redis.list
sudo apt-get update
```

The `lsb_release -cs` command returns your Ubuntu release codename (`resolute` for Ubuntu 26.04). The repository entry uses this codename to select packages for your Ubuntu release.

{{% notice Note %}}
Download the signing key from `https://packages.redis.io/keys/deb`. Redis replaced its package signing key in December 2026 after the previous key was revoked. Downloading a key from `https://packages.redis.io/gpg` no longer works.
{{% /notice %}}

## Verify the repository

Verify that the fingerprint of the installed signing key matches the fingerprint that's published by Redis:

```bash
gpg --show-keys --with-fingerprint /usr/share/keyrings/redis-archive-keyring.gpg
```

The output is similar to:

```output
pub   rsa4096 2026-12-16 [SC]
      7D18 B311 8601 AE8E 7164  060C 1DAF BC58 6C45 B649
uid                      Redis (DEB Repository Signing) <core-platform-scrum@redis.com>
```

Ensure that the fingerprint on the second line is an exact match.

Confirm that `apt` selects the Redis package from the official Redis repository:

```bash
apt policy redis
```

The first few lines of the output are similar to:

```output
redis:
  Installed: (none)
  Candidate: 6:8.12.2-1rl1~resolute1
  Version table:
     6:8.12.2-1rl1~resolute1 500
        500 https://packages.redis.io/deb resolute/main arm64 Packages
```

Your version number might be newer. Find the `Candidate` version in the version table and check that `https://packages.redis.io/deb` appears under it.

## What you've accomplished and what's next

You've verified that your Arm server uses 4 KB kernel pages. You've added the official Redis package repository and confirmed the signing key fingerprint.

Next, you'll install Redis on the server and verify that it runs.
