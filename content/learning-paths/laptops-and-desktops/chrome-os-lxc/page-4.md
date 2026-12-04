---
title: "Manage containers, registries, and images"
description: "Manage Ubuntu and multi-distro container lifecycles, configure Podman registries, search image tags, and clean up images on ChromeOS."
weight: 5
layout: "learningpathall"
---

## Manage Distrobox containers

Run container lifecycle commands from your Debian 13 Baguette host terminal. If you're still inside the Ubuntu container, leave it first with `exit`.

List all Distrobox containers along with their status and base image:

```bash
distrobox list
```

Enter an existing container:

```bash
distrobox enter u26
```

Stop a running container:

```bash
distrobox stop u26
```

Remove a container when you no longer need it:

```bash
distrobox rm u26
```

{{% notice Note %}}
Removing a Distrobox container deletes the container root filesystem and installed packages, while leaving your personal files in your home directory intact on the Baguette host.
{{% /notice %}}

## Configure Podman registries and search tags

Optionally, configure default search registries so `podman search` works without specifying full registry hostnames. Create `$HOME/.config/containers/registries.conf` on the Debian host:

```bash
mkdir -p ~/.config/containers
cat << 'EOF' > ~/.config/containers/registries.conf
unqualified-search-registries = ["docker.io", "quay.io"]
EOF
```

List available Ubuntu image tags from Docker Hub. Pass `--limit 500` so newer release tags aren't truncated by default search limits:

```bash
podman search --list-tags --limit 500 docker.io/library/ubuntu
```

You can also create containers for other Arm-compatible Linux distributions alongside Ubuntu. For example, create and enter an Alpine Linux container:

```bash
distrobox create --yes --name alpine --image docker.io/library/alpine:latest
distrobox enter alpine
```

Return to the Debian host by leaving the Alpine container:

```bash
exit
```

Create and enter a Fedora container using the official Fedora Toolbx image:

```bash
distrobox create --yes --name fedora --image registry.fedoraproject.org/fedora-toolbox:latest
distrobox enter fedora
```

Leave the Fedora container to return to the Debian host:

```bash
exit
```

## Manage local container images

Over time, downloaded container images consume disk space in your Linux environment.

List all container images stored locally by Podman:

```bash
podman images
```

Remove the Alpine and Fedora containers, because Podman can't remove an image while a container uses it:

```bash
distrobox rm --force alpine fedora
```

Remove the unused Alpine image:

```bash
podman rmi docker.io/library/alpine:latest
```

## Clone and back up environments

Before making major configuration changes to a development container, you can clone it to a new container name:

```bash
distrobox create --clone u26 --name u26-backup
```

To back up your entire Linux environment, including host files and Podman container storage, open ChromeOS **Settings > About ChromeOS > Developers > Linux development environment > Backup & restore** and save a backup archive to local storage or Google Drive.

## What you've accomplished

You set up an Ubuntu 26.04 container workflow on an Arm-based Chromebook using ChromeOS Baguette, Podman, and Distrobox. You verified file sharing, exported desktop apps to the ChromeOS launcher, and learned how to manage container lifecycles, registries, and images. For official documentation, see the further reading links.
