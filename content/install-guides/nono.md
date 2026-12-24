---
title: nono
description: Install nono and run a process under Landlock on Arm Linux.
minutes_to_complete: 5
official_docs: https://nono.sh/
author: Andrew Pickard
test_images:
test_maintenance: false
weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

Install nono and run a process under Landlock on Arm Linux.

Landlock is a stackable Linux Security Module (LSM) introduced in kernel 5.13 that lets unprivileged processes restrict their own access to files, network ports, and other resources, in order to create sandboxes.

## Before you begin

Use a fresh Ubuntu 24.04 Arm64 system with Bash, sudo access and outbound HTTPS. Run the commands as the same user throughout.

Use a kernel built with Landlock enabled. Check the active Linux security modules on Ubuntu:

```bash
sudo apt-get update
sudo apt-get install -y curl ca-certificates tar gzip coreutils
sudo cat /sys/kernel/security/lsm
```

Check for `landlock` in the list at the final line of output, before continuing.

## Install nono

```bash
mkdir -p "$HOME/.local/bin"
installer=$(mktemp)
curl -fsSL https://nono.sh/install.sh -o "$installer" &&
  NONO_INSTALL_DIR="$HOME/.local/bin" sh "$installer"
rm -f "$installer"
export PATH="$HOME/.local/bin:$PATH"
```

Add the PATH export to your shell startup file for future sessions.

## Verify the installation

Within a temporary directory, run `uname -m` inside the sandbox. Running from a clean directory avoids conflict with nono's default policy, which simplifies initial configuration.

```bash
nono --version
(
  set -e
  work=$(mktemp -d /tmp/nono-check.XXXXXXXX)
  trap 'rmdir -- "$work"' EXIT
  cd "$work"
  nono run --allow-cwd -- /usr/bin/uname -m
)
```

The expected output is:

```bash
aarch64
```

