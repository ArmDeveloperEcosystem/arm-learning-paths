---
title: Gregale CLI
draft: true
description: Install the Gregale command-line interface on macOS with Apple silicon and verify that npm selected the native Arm64 executable.
minutes_to_complete: 5
author: Poyraz Küçükarslan
official_docs: https://gregale.dev/docs/install
test_maintenance: false

### FIXED, DO NOT MODIFY
weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

The Gregale command-line interface (CLI) lets you deploy and inspect applications from your terminal. On a Mac with Apple silicon, npm installs a JavaScript launcher and a separate native executable. You can verify both without signing in or deploying an application.

## Check your Node.js architecture

Use a native installation of Node.js 18 or later with npm. Open Terminal and check which architecture Node.js uses.

```bash
node -p 'process.platform + " " + process.arch'
```

On Apple silicon, expect this output.

```output
darwin arm64
```

If you see `darwin x64`, Node.js is running under Rosetta. Switch to the Arm64 build of Node.js and repeat the check before installing the CLI. The launcher selects a binary based on the architecture of the Node.js process.

## Install the CLI on macOS

{{% notice Note %}}
These commands use Gregale CLI 0.1.18-rc.408. To use a different version, choose one from the [Gregale CLI releases](https://github.com/poyrazK/faas/releases) and omit the leading `v` in the npm command.
{{% /notice %}}

Create a directory for a local installation. This keeps the CLI separate from any global installation.

```bash
mkdir gregale-cli-test
cd gregale-cli-test
npm install --prefix "$PWD" --ignore-scripts --include=optional --no-audit --no-fund gregale@0.1.18-rc.408
```

The platform package is an optional npm dependency. The `--include=optional` flag includes it even if your npm configuration usually skips optional dependencies.

## Verify the native executable

The file in `node_modules/.bin` launches the CLI. To check the architecture of the executable itself, inspect the file in the platform package.

```bash
file node_modules/@gregale/cli-darwin-arm64/bin/gregale
```

The output identifies an Arm64 Mach-O executable.

```output
node_modules/@gregale/cli-darwin-arm64/bin/gregale: Mach-O 64-bit executable arm64
```

Run the launcher from your installation directory to verify that it can start the native executable.

```bash
./node_modules/.bin/gregale version
```

For the version in this guide, the command prints the following line.

```output
gregale v0.1.18-rc.408
```

If the launcher reports a missing platform package, check the Node.js architecture again. Install in a fresh directory on your Mac instead of copying `node_modules` from a machine that uses a different architecture.
