---
title: Gregale CLI
draft: true
description: Install the Gregale command-line interface on Arm Linux or macOS with Apple silicon and verify that npm selected the native Arm64 executable.
minutes_to_complete: 5
author: Poyraz Küçükarslan
official_docs: https://gregale.dev/docs/install
test_images:
- ubuntu:latest
test_maintenance: false

### FIXED, DO NOT MODIFY
weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

Use the Gregale command-line interface (CLI) to deploy, inspect, and manage applications on the Gregale cloud platform from your terminal.

On Arm Linux and macOS with Apple silicon, npm installs a JavaScript launcher and a separate native executable. You can verify both without signing in or deploying an application.

## Before you begin

Gregale CLI requires Node.js 18 or later with npm.

### Install Node.js on Arm Linux

On Ubuntu 24.04 or later, install Node.js and npm using `apt`:

```bash { target="ubuntu:latest" }
sudo apt update
sudo apt install -y nodejs npm
```

For other Linux distributions, use the appropriate package manager or download an Arm64 version from the [Node.js download page](https://nodejs.org/en/download).

### Install Node.js on macOS

On macOS with Apple silicon, install a native Arm64 version of Node.js. If you use [Homebrew](https://brew.sh/), run:

```bash
brew install node
```

You can also download the macOS Arm64 installer from the [Node.js download page](https://nodejs.org/en/download).

## Check your architecture

Check your operating system and CPU architecture:

```bash { target="ubuntu:latest" }
uname -s -m
```

On Arm Linux, the expected output is:

```output
Linux aarch64
```

On macOS with Apple silicon, the expected output is:

```output
Darwin arm64
```

Check the Node.js version and the platform and architecture that Node.js reports:

```bash { target="ubuntu:latest" }
node --version
node -p 'process.platform + " " + process.arch'
npm --version
```

The version numbers vary. On Arm Linux, the output is similar to:

```output
v18.19.1
linux arm64
9.2.0
```

On macOS with Apple silicon, the output is similar to:

```output
v25.8.1
darwin arm64
11.11.0
```

Although the Linux kernel uses the architecture name `aarch64`, Node.js reports it as `arm64`. If Node.js reports `x64`, switch to an Arm64 build of Node.js and repeat the check before installing the CLI. On macOS, `darwin x64` indicates that Node.js is running under Rosetta. The launcher selects a binary based on the platform and architecture of the Node.js process.

## Install Gregale CLI

{{% notice Note %}}
The following commands use Gregale CLI version 0.1.18-rc.408. The same commands work with other versions. Replace the version in these steps with your version of choice. To find the latest version, see the [Gregale CLI releases](https://github.com/poyrazK/faas/releases).
{{% /notice %}}

Create a directory for a local installation. This keeps the CLI separate from any global installation.

```bash { target="ubuntu:latest" }
mkdir gregale-cli-test
cd gregale-cli-test
npm install --prefix "$PWD" --ignore-scripts --include=optional --no-audit --no-fund gregale@0.1.18-rc.408
```

The platform package is an optional npm dependency. The `--include=optional` flag includes it even if your npm configuration usually skips optional dependencies.

## Verify the native executable on Arm Linux

The file in `node_modules/.bin` launches the CLI. To check the architecture of the Linux executable itself, inspect the file in the platform package:

```bash { target="ubuntu:latest" }
file node_modules/@gregale/cli-linux-arm64/bin/gregale
```

The output identifies an AArch64 ELF executable and is similar to:

```output
node_modules/@gregale/cli-linux-arm64/bin/gregale: ELF 64-bit LSB executable, ARM aarch64, ...
```

## Verify the native executable on macOS

To check the architecture of the macOS executable, inspect the file in the platform package:

```bash
file node_modules/@gregale/cli-darwin-arm64/bin/gregale
```

The output identifies an Arm64 Mach-O executable.

```output
node_modules/@gregale/cli-darwin-arm64/bin/gregale: Mach-O 64-bit executable arm64
```

## Verify Gregale CLI

On Arm Linux or macOS, run the launcher from your installation directory to verify that it can start the native executable:

```bash { target="ubuntu:latest" }
./node_modules/.bin/gregale version
```

For the version in this guide, the command prints the following line.

```output
gregale v0.1.18-rc.408
```

If the launcher reports a missing platform package, check the Node.js architecture again. Install in a fresh directory on the Arm Linux or macOS system instead of copying `node_modules` from a machine that uses a different operating system or architecture.

With Gregale CLI installed, you can sign in to Gregale, deploy a starter API from your terminal, and verify that it responds at its live URL. See [Deploy your first app](https://gregale.dev/docs/getting-started).
