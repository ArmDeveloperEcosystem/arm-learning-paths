---
title: Firecracker
description: Install the Firecracker VMM and boot an Arm64 Linux microVM using KVM.
minutes_to_complete: 30
official_docs: https://github.com/firecracker-microvm/firecracker
author: Andrew Pickard
test_images:
test_maintenance: false
weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

Install the Firecracker VMM and boot an Arm64 Linux microVM using KVM.

## Before you begin

Use a fresh Ubuntu 24.04 Arm64 system with Bash, sudo access and outbound HTTPS. Run the commands as the same user throughout.

Install the host tools on Ubuntu Arm64. Confirm that the audit user can access /dev/kvm.

You can optionally set PROJECT_ROOT to specify the installation directory. Leaving it unset defaults to your home directory.

```bash
export PROJECT_ROOT="${PROJECT_ROOT:-$HOME}"
sudo apt-get update
sudo apt-get install -y ca-certificates tar gzip curl e2fsprogs squashfs-tools util-linux coreutils
uname -m
export FIRECRACKER_HOME="$PROJECT_ROOT/firecracker-sandbox"
mkdir -p "$FIRECRACKER_HOME"
test -r /dev/kvm && echo Error: /dev/kvm not readable
test -w /dev/kvm && echo Error: /dev/kvm not writeable
KVMGRP=`stat -c "%G" /dev/kvm`
groups | grep -qw $KVMGRP || echo Error: you need to be a member of group $KVMGRP
```

If you see the error about /dev/kvm then you need to use a machine with virtualization enabled, or use a "metal" cloud instance.

If you see the error about group membership then add yourself:

```bash
sudo usermod -aG $KVMGRP "$USER"
newgrp $KVMGRP
```

## Download the guest artifacts

The kernel and root filesystem are pinned together so the checksums below can verify this known pair. Download the two guest artifacts from the public Firecracker CI snapshot used for this host. Run the verification block before building the guest disk. It exits with an error if either download differs from the original.

```bash
cd "$FIRECRACKER_HOME"
(
  set -e
  base=https://s3.amazonaws.com/spec.ccfc.min/firecracker-ci/20261125-454a9e84e707-0/aarch64
  curl -fSLo vmlinux "$base/vmlinux-6.1.188"
  curl -fSLo ubuntu-24.04.squashfs "$base/ubuntu-24.04.squashfs"
  sha256sum -c <<'SUMS'
1e92460f556e7f63fd7ce5c7e5e3b485a1a858af8303c4f8891a0d7ea1dc289f  vmlinux
9a038be60966e86050f2aeb41b201e886d1e5cb9207bd399ea01a0dc5a5ae7f9  ubuntu-24.04.squashfs
SUMS
)
```

## Install the Virtual Machine Monitor (VMM)

Use the current upstream release.

```bash
release=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/firecracker-microvm/firecracker/releases/latest)
version=${release##*/}
curl -fSLo firecracker.tgz "https://github.com/firecracker-microvm/firecracker/releases/download/$version/firecracker-$version-aarch64.tgz"
tar -xzf firecracker.tgz "release-$version-aarch64/firecracker-$version-aarch64"
install -m 0755 "release-$version-aarch64/firecracker-$version-aarch64" firecracker
./firecracker --version
```

## Verify the installation

Create a disposable ext4 disk from the Ubuntu image and boot directly into a serial shell. Run this block once in the artifact directory. Allow at least 5 GiB for temporary files.

```bash
(
  set -eu
  tmp=$(mktemp -d -p "$PWD")
  cd "$tmp"
  sudo unsquashfs -d guest ../ubuntu-24.04.squashfs
  truncate -s 2G guest.ext4
  sudo mkfs.ext4 -q -F -d guest guest.ext4
  cat > boot.json <<'JSON'
{
  "boot-source": {"kernel_image_path":"../vmlinux","boot_args":"console=ttyS0 reboot=k panic=1 pci=off root=/dev/vda rw init=/bin/sh"},
  "drives": [{"drive_id":"root","path_on_host":"guest.ext4","is_root_device":true,"is_read_only":false}],
  "machine-config": {"vcpu_count":1,"mem_size_mib":512}
}
JSON
  ../firecracker --no-api --config-file boot.json
)
```

At the guest prompt, run:

```bash
uname -m
```

The expected output is:

```bash
aarch64
```

To exit, run:

```bash
sync
exit
```

Exiting the shell triggers a kernel panic, bypassing normal shutdown. If you’ve written files inside the guest and want to keep the disk, sync flushes pending writes before you exit. It’s a precaution for preserving data, and not strictly needed for this smoke test, since we did not write any files.

## Clean up

The temporary directories contain only the verification guest and can be removed after shutdown. Sudo is necessary because the guest filesystem is owned by root.

```bash
cd $FIRECRACKER_HOME
for f in `ls | grep "tmp\."`; do sudo rm -r --one-file-system -- ./$f; done
```
