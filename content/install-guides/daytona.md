---
title: Set up Daytona and verify an Arm64 sandbox
description: Install the Daytona Python SDK, configure cloud access, and verify that Python runs in an Arm64 Linux sandbox.
minutes_to_complete: 15
lastmod: 2026-12-04
official_docs: https://www.daytona.com/docs/python-sdk
author: Sai Ram Varma Budharaju
test_images:
test_maintenance: false
weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
draft: true
---

[Daytona](https://www.daytona.com/docs) provides cloud sandboxes that you can create, run commands in, and delete through its Python SDK.

You'll install the SDK locally and verify the operating system, Python version, and architecture inside an Arm64 Linux sandbox. Your development computer can use a different architecture; the example explicitly requests Arm64 for the remote sandbox.

## Before you begin

Run the setup commands in a Bash or Zsh terminal on Ubuntu 22.04 or later, or macOS. You need:

- Python 3.10 or later, with `pip` and virtual environment support
- `curl` and internet access to PyPI and Daytona
- A [Daytona account](https://app.daytona.com) with Linux sandbox access and available credits
- Permission to create project API keys and manage sandboxes

Sandbox use consumes account credits. You can check the selected organization's balance in [Wallet](https://app.daytona.com/dashboard/billing/wallet).

Check that your local Python version is 3.10 or later:

```bash
python3 --version
```

If it reports an older version, install a supported version from [Python downloads](https://www.python.org/downloads/) before continuing. If needed, replace `python3` below with its versioned command, such as `python3.12`. This guide was tested with Python 3.12.

## Install and verify the Python SDK

A virtual environment keeps the SDK dependencies separate from other Python projects. Create a working directory and activate the environment:

```bash
mkdir -p daytona-arm64
cd daytona-arm64
python3 -m venv .venv
source .venv/bin/activate
```

{{% notice Note %}}
Tested with SDK 2.7.0. For other versions, check [Daytona releases](https://pypi.org/project/daytona/#history) and API compatibility.
{{% /notice %}}

```bash
python -m pip install "daytona==2.7.0"
```

Confirm that Python can import the Daytona client and report the installed package version:

```bash
python -c 'from daytona import Daytona; from importlib.metadata import version; print("Daytona SDK:", version("daytona"))'
```

Expected output:

```output
Daytona SDK: 2.7.0
```

Next, configure cloud access from the same terminal.

## Configure a project and API key

A project groups the resources its API key can access. In the [Daytona dashboard](https://app.daytona.com), select your organization and project. Alternatively, use the project switcher to **Create Project** and name it `arm64-install-check`.

With that project selected, open [API Keys](https://app.daytona.com/dashboard/keys), select **Create API Key**, and name it `arm64-install-check`.

Select **Restricted**, then enable **Sandboxes → Write** and **Delete**. Read access is included automatically. These permissions cover sandbox creation, command execution, and cleanup. Create the key and copy its value.

![Daytona API key permissions with Restricted selected and Sandboxes Write and Delete enabled for creating, using, and deleting sandboxes.#center](/install-guides/_images/daytona/daytona-api-key-permissions.png "Enable sandbox Write and Delete permissions")

In your terminal, load `DAYTONA_API_KEY`, which the SDK reads when connecting. The prompt hides the key:

```bash
export DAYTONA_API_KEY="$(python -c 'import getpass; print(getpass.getpass("Daytona API key: "))')"
```

Paste the key and press Enter; its value stays out of shell history. Keep this terminal open, and exclude the key from source files and screenshots.

## Select an Arm64 region

Choose a region available to your organization, then check its Arm64 capacity. Region availability alone doesn't establish which CPU architectures it supports.

List the available regions:

```bash
curl --fail --silent --show-error \
  --header "Authorization: Bearer $DAYTONA_API_KEY" \
  https://api.daytona.com/regions \
  -o regions.json
python -m json.tool regions.json
```

Choose a region with `available: true`. Replace the placeholder with its ID so the Python example creates the sandbox there:

```bash
export DAYTONA_REGION="REPLACE_WITH_REGION_ID"
```

If the region entry includes `api_base_url`, configure the SDK to use that exact endpoint:

```bash
export DAYTONA_V2_API_URL="REPLACE_WITH_API_BASE_URL"
```

Otherwise, use the default endpoint:

```bash
unset DAYTONA_V2_API_URL
```

Next, check which CPU architectures are available in your selected region:

```bash
curl --fail --silent --show-error --get \
  --header "Authorization: Bearer $DAYTONA_API_KEY" \
  --data-urlencode "region_ids=$DAYTONA_REGION" \
  https://api.daytona.com/cpu-catalog \
  -o cpu-catalog.json
python -m json.tool cpu-catalog.json
```

In `arches`, find `id: arm64` with `available: true` and your region in `region_ids`. This excerpt shows Arm64 availability in N. Virginia:

```json
{
  "id": "arm64",
  "available": true,
  "region_ids": ["us-east-iad-1"]
}
```

Use your own response because availability can change. If Arm64 is unavailable, select another region and repeat the check. See [Daytona CPU availability](https://www.daytona.com/docs/linux-sandboxes#list-cpu-types).

## Create and verify an Arm64 sandbox

The example requests `cpu_arch="arm64"` and uses Daytona's default image, which supplied Linux and Python in the verified run. It runs the verification commands inside the sandbox and deletes it afterward.

Save the following code as `verify_daytona_arm64.py` in your `daytona-arm64` directory:

```python
import os

from daytona import Daytona


region = os.environ.get("DAYTONA_REGION", "")
if not region or region == "REPLACE_WITH_REGION_ID":
    raise SystemExit("Set DAYTONA_REGION to an available Arm64 region.")
if not os.environ.get("DAYTONA_API_KEY"):
    raise SystemExit("Set DAYTONA_API_KEY before running this program.")

guest_code = """
import platform

machine = platform.machine()
print(f"Operating system: {platform.system()}")
print(f"Python version: {platform.python_version()}")
print(f"Python architecture: {machine}")
if machine not in ("aarch64", "arm64"):
    raise SystemExit(f"Expected Arm64, received {machine}")
"""

with Daytona() as daytona:
    sandbox = None
    try:
        sandbox = daytona.v2.create(
            region=region,
            cpu_arch="arm64",
            wait_seconds=120,
            create_timeout_seconds=180,
            lifecycle_policy={"timeout_seconds": 300, "on_timeout": "delete"},
        )
        print(f"Sandbox ID: {sandbox.id}", flush=True)
        if sandbox.image is not None:
            print(f"Image: {sandbox.image.name or sandbox.image.id}", flush=True)
        if sandbox.state != "started":
            raise RuntimeError(f"Sandbox is not ready: {sandbox.state}")

        result = sandbox.exec("uname -m", timeout=30)
        if result.exit_code != 0:
            raise RuntimeError(f"Architecture command failed: {result.output}")
        machine = result.output.strip()
        print(f"Guest kernel architecture: {machine}")
        if machine not in ("aarch64", "arm64"):
            raise RuntimeError(f"Expected an Arm64 guest kernel, received {machine}")

        result = sandbox.exec(argv=["python3", "-c", guest_code], timeout=30)
        print(result.output, end="")
        if result.exit_code != 0:
            raise RuntimeError("Guest Python verification failed.")
        print("Arm64 verification passed.")
    finally:
        if sandbox is not None:
            daytona.v2.delete(sandbox)
            print("Sandbox deleted.")
```

Run the program from the terminal where you activated `.venv` and set the API key and region:

```bash
python verify_daytona_arm64.py
```

The output is similar to this captured result. The sandbox ID and default image's Python version can vary:

```output
Sandbox ID: sbx_...
Image: daytona-base
Guest kernel architecture: aarch64
Operating system: Linux
Python version: 3.12.16
Python architecture: aarch64
Arm64 verification passed.
Sandbox deleted.
```

Confirm that both architecture lines show `aarch64` or `arm64`. This verifies that Python and shell commands ran in the Arm64 sandbox.

## Clean up

The script attempts to delete the sandbox even if verification fails. It also requests automatic deletion after five minutes.

Confirm in the dashboard that the printed sandbox ID is no longer active. If your terminal closed or a request failed, inspect the project's sandbox list and delete any resource left by this run.

Clear the shell variables and leave the virtual environment:

```bash
unset DAYTONA_API_KEY DAYTONA_REGION DAYTONA_V2_API_URL
deactivate
```

Revoke the API key if you created it only for this check.

## Troubleshoot setup issues

| Problem | Action |
| --- | --- |
| `No module named daytona` or missing `v2` | Activate `.venv` and reinstall with `python -m pip install "daytona==2.7.0"`. Run the example with the same `python` command. |
| Creating `.venv` fails | Confirm Python is 3.10 or later. On Ubuntu, run `sudo apt install python3-venv`, then retry `python3 -m venv .venv`. |
| Authentication fails | Load `DAYTONA_API_KEY` again in the terminal running the example. Check that the key belongs to the selected project and hasn't expired or been revoked. |
| A request returns `403` | Check the key's sandbox Write and Delete permissions. If the error includes `FEATURE_NOT_ENABLED`, confirm that the organization has Linux sandbox access. |
| No Arm64 capacity or sandbox isn't ready | Refresh the region and CPU catalog responses. Try another available Arm64 region and check credits and project limits. Clean up any failed attempt before retrying. |
| Guest reports `x86_64` | Confirm the example specifies `cpu_arch="arm64"` and your selected region offers Arm64. Delete the failed sandbox. |
| Deletion fails | Check Delete permission and inspect the printed sandbox ID in the dashboard. Delete it there if it remains active. |

For further operations, see the [Daytona Python SDK reference](https://www.daytona.com/docs/python-sdk).
