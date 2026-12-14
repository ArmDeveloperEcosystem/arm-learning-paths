---
title: Weeny Cloud CLI
description: Install the Weeny Cloud command-line tool on Arm Linux or macOS on Apple silicon and verify the installation.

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
additional_search_terms:
- weeny-cloud
- nodejs
- npm
- npx
- ssh
- arm64
- aarch64
---

The Weeny Cloud CLI sends local projects to Weeny Cloud Linux servers and manages deployments and SSH connections. You'll install the CLI on your Arm Linux or macOS development machine, then verify the local installation before signing in.

## Before you begin

The CLI requires a native Arm build of Node.js 22 or later with npm. If you already have a compatible build of Node.js with npm, skip to [Check Node.js](/install-guides/weeny-cloud-cli/#check-nodejs).

### Install Node.js on Ubuntu or Debian

Use the NodeSource repository to install Node.js 22 and npm on 64-bit Arm Ubuntu or Debian:

```bash
sudo apt update && sudo apt install -y curl
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt install -y nodejs
```
For other Linux distributions, see the [NodeSource distribution instructions](https://github.com/nodesource/distributions/blob/master/DEV_README.md).

### Install Node.js on macOS

On macOS, you can install Node.js 22 from the command line with [Homebrew](https://brew.sh/). You can also use another installer, such as [nvm](https://github.com/nvm-sh/nvm). 

Homebrew installs the `node@22` formula without linking it, so add it to your `PATH`:

```bash
brew install node@22
export PATH="$(brew --prefix node@22)/bin:$PATH"
```

To keep that path in new terminals, add the `export PATH` line to your `~/.zshrc`.

### Check Node.js

Check your Node.js version and architecture, then check that npm is available:

```bash
node --version
node -p process.arch
npm --version
```

The output is similar to:

```output
v22.24.0
arm64
10.9.9
```

The `node -p process.arch` command prints `arm64`, confirming that Node.js is running as an Arm build.

## Install the Weeny Cloud CLI

{{% notice Note %}}
The example commands use Weeny Cloud CLI version `0.18.2`. To use another version, replace `0.18.2` in the commands. 

To find the latest version, run the following command: 

```bash
npm view weeny-cloud versions
```
{{% /notice %}}

Install the npm package for your user and add its executable directory to the `PATH` of the current shell:

```bash
npm install --global --prefix "$HOME/.local" weeny-cloud@0.18.2
export PATH="$HOME/.local/bin:$PATH"
```

To keep that path in new terminals, add the `export` line to your shell startup file. On macOS, this is `~/.zshrc` for Zsh. On Linux, this is `~/.bashrc` for interactive Bash.

## Verify the installation

Check that the CLI can print its SSH usage:

```bash
weeny-cloud help ssh
```

The output starts with a usage line similar to:

```output
npx weeny-cloud ssh [--server SERVER] [ssh-options] [--] [command]
```

If the shell can't find `weeny-cloud`, repeat the `export` command in the current terminal. 

You can also verify the package without adding it to your `PATH`:

```bash
npx --yes weeny-cloud@0.18.2 help ssh
```

## Next steps

To connect to a server, install an [OpenSSH client](/install-guides/ssh/) if your machine needs one. For more information about deploying Weeny Cloud from your terminal, see the [Weeny Cloud guide](https://weeny.cloud/use-with).
