---
title: Cloudflare Sandbox SDK
description: Build the Cloudflare Sandbox SDK shim and run the minimal Worker on Arm Linux with local Docker.
minutes_to_complete: 30
official_docs: https://developers.cloudflare.com/sandbox/
author: Andrew Pickard
test_images:
test_maintenance: false
weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

Build the Cloudflare Sandbox SDK shim and run the minimal Worker on Arm Linux with local Docker.

## Before you begin

Use a fresh Ubuntu 24.04 Arm64 system with Bash, sudo access and outbound HTTPS. Run the commands as the same user throughout.
Install core packages:

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates coreutils
```

## Install Docker Engine

If Docker isn't already installed, follow the [Docker Engine install guide](/install-guides/docker/docker-engine/):

```bash
curl -fsSL get.docker.com -o get-docker.sh && sh get-docker.sh
sudo usermod -aG docker "$USER"
newgrp docker
```

Verify docker installation:

```bash
docker version --format 'Docker Engine {{.Server.Version}}'
docker compose version
docker buildx version
```

The output is similar to:

```output
Docker Engine 29.10.2
Docker Compose version v5.8.1
github.com/docker/buildx v0.39.1 334b63fe2bb0f0e89a8fd067704a0d113f57ec25
```

## Install Node.js and prepare the Worker

Install the latest patch of Node.js 24 LTS for Linux Arm64 from the official binary distribution.

```bash
sudo apt-get install -y xz-utils python3 openssl file
stage=$(mktemp -d)
cd "$stage"
base=https://nodejs.org/dist/latest-v24.x
curl -fsSLO "$base/SHASUMS256.txt"
archive=$(awk '/ node-v[^ ]*-linux-arm64.tar.xz$/ {print $2}' SHASUMS256.txt)
curl -fsSLO "$base/$archive"
grep -F "  $archive" SHASUMS256.txt | sha256sum -c -
sudo tar -xJf "$archive" -C /usr/local --strip-components=1
node --version
npm --version
```

Use the SDK revision matching the minimal template and shim. The Wrangler patch below targets the bundled CLI in 4.168.0. To unpin and use the latest versions, follow the instructions in the two commented lines.

You can optionally set PROJECT_ROOT to specify the installation directory. Leaving it unset defaults to your home directory.

```bash
export PROJECT_ROOT="${PROJECT_ROOT:-$HOME}"
git clone https://github.com/cloudflare/sandbox-sdk.git "$PROJECT_ROOT/sandbox-sdk"
sdk="$PROJECT_ROOT/sandbox-sdk"
git -C "$sdk" checkout --detach 61cac81b53334b314e4a4daf04486b9cee9b65c2     # to unpin, delete this line
mkdir "$PROJECT_ROOT/cloudflare-minimal"
cd "$PROJECT_ROOT/cloudflare-minimal"
git -C "$sdk" archive HEAD:examples/minimal | tar -x
npm install --save-dev --save-exact wrangler@4.168.0           # to unpin, delete from '@' to end of line
```

## Build the native shim

```bash
docker buildx version
stage=$(mktemp -d)
docker buildx build --platform linux/arm64 --target image \
  -f "$PROJECT_ROOT/sandbox-sdk/images/sandbox-tools/Dockerfile" \
  --output "type=local,dest=$stage" "$PROJECT_ROOT/sandbox-sdk"
cd "$PROJECT_ROOT/cloudflare-minimal"
install -m 0755 "$stage/usr/local/bin/sandbox-shim" sandbox-shim
file sandbox-shim  # expect ELF 64-bit, ARM aarch64
```

Wrangler 4.168.0 hardcodes AMD64 in two places in its local container path. Create and run the following patch after installing Wrangler. The patch has been tested on Wrangler 4.168.0 but is likely to work on other versions.

```bash
cat > patch_wrangler.py <<'PY'
from pathlib import Path
import re
import shutil
import json

root = Path("node_modules/wrangler")
path = root / "wrangler-dist/cli.js"
backup = path.with_name("cli.js.original")
version = json.loads( (root / "package.json").read_text() )["version"]
source = path.read_text()
platform = ( '(process.arch === "arm64" ? "linux/arm64" : "linux/amd64")' )
patches = [
    ( "Local image pull", r'("pull",\s*options\.image_uri,\s*"--platform",\s*)"linux/amd64"' ),
    ( "Local Dockerfile build", r'(args: options\.image_vars,\s*platform:\s*)"linux/amd64"' ),
]

for description, pattern in patches:
    source, count = re.subn( pattern, lambda match: match.group(1) + platform, source )
    if count != 1:
        raise RuntimeError( f"{description}: expected one match, found {count}. No changes written." )
    print(f"Prepared patch: {description}")

if not backup.exists():
    shutil.copy2(path, backup)
    print(f"Backup: {backup}")

path.write_text(source)
print("Wrangler patched successfully.")
PY
python3 patch_wrangler.py
```

Use the locally built shim in the upstream Alpine image and launch the development Worker on loopback.

```bash
sed -i '/^FROM .* AS sandbox-tools$/d; s|^COPY --from=sandbox-tools /usr/local/bin/sandbox-shim |COPY --chmod=755 sandbox-shim |' Dockerfile
npm run dev -- --ip 127.0.0.1 --port 8787
```

## Verify the installation

From another terminal, ask the Worker to run a command inside its container.

```bash
curl --fail-with-body http://127.0.0.1:8787/sandboxes/test/exec \
  -H 'Content-Type: application/json' -d '{"argv":["uname","-m"]}'
```

Expected output:

```bash
{"exitCode":0,"stdout":"aarch64\n","stderr":""}
```

Stop Wrangler with Ctrl+C before reusing the port.
