---
title: Weeny Cloud CLI
description: Install the Weeny Cloud command-line tool on Arm Linux or macOS on Apple silicon and verify the installation.

draft: true 

minutes_to_complete: 5
author: Theo McCabe
official_docs: https://weeny.cloud/docs
test_images:
- ubuntu:latest
test_maintenance: false
weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

The Weeny Cloud command-line interface (CLI) sends local projects to Weeny Cloud Linux servers and manages deployments and SSH connections. This guide installs the CLI on your Arm Linux or Apple silicon development machine. You can verify the local installation before signing in.

## Before you begin

Use a native Arm build of Node.js 22 or later with npm. Download the build for your operating system from the [Node.js downloads page](https://nodejs.org/en/download).

Check your Node.js version and architecture, then check that npm is available.

```bash
node --version
node -p process.arch
npm --version
```

`node -p process.arch` should print `arm64` on both platforms. If it prints `x64`, install the Arm64 Node.js build. On Apple silicon, also check that your terminal runs natively. `uname -m` prints `arm64` in a native terminal and `x86_64` in a terminal running under Rosetta.

## Install the CLI

{{% notice Note %}}
The examples use Weeny Cloud CLI version `0.18.2`. To use another version, replace `0.18.2` in the commands. Find the current version in the [npm registry](https://registry.npmjs.org/weeny-cloud/latest).
{{% /notice %}}

Install the npm package for your user and add its executable directory to the current shell's `PATH`.

```bash
npm install --global --prefix "$HOME/.local" weeny-cloud@0.18.2
export PATH="$HOME/.local/bin:$PATH"
```

To keep that path in new terminals, add the `export` line to your shell startup file, such as `~/.bashrc` for interactive Bash or `~/.zshrc` for Zsh.

## Verify the installation

Check that npm lists `weeny-cloud@0.18.2` in the chosen directory and that the CLI can print its SSH usage.

```bash
npm ls --global --prefix "$HOME/.local" --depth=0 weeny-cloud
weeny-cloud help ssh
```

The help output starts with a usage line similar to the following.

```output
npx weeny-cloud ssh [--server SERVER] [ssh-options] [--] [command]
```

If the shell cannot find `weeny-cloud`, repeat the `export` command in the current terminal. You can also verify the package without adding it to your `PATH`.

```bash
npx --yes weeny-cloud@0.18.2 help ssh
```

## Next steps

To connect to a server, install an [OpenSSH client](/install-guides/ssh/) if your machine needs one. See the Weeny Cloud guide to [deploy from your terminal](https://weeny.cloud/use-with).
