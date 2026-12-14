---
title: Daytona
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

[Daytona](https://www.daytona.com/docs) provides isolated cloud environments called sandboxes for running code and testing applications. Use its Python SDK to create a sandbox, run commands in it, and delete it when you're done.

You'll install the SDK on your development computer and use it to request a remote Arm64 Linux sandbox. Inside the sandbox, you'll check the operating system, Python version, and CPU architecture. You can run the example from a development computer with a different CPU architecture.

## Before you begin

These steps were tested on a Mac with Apple Silicon running macOS and on an Arm Linux system (`aarch64`) running Ubuntu 24.04 LTS. Run the setup commands in Bash or Zsh on your development computer.

Before continuing, check that you have the following prerequisites.

- Python 3.10 or later, with `pip` and virtual environment support
- `curl` and internet access to PyPI and Daytona
- A [Daytona account](https://app.daytona.com) with Linux sandbox access and available credits
- Permission to create project API keys and manage sandboxes

If you sign up on Daytona's Starter plan, you get a one-time $200 compute credit with no credit card required. Running a sandbox uses the selected organization's credits. Before you start, check the organization's remaining balance in the [Daytona Wallet](https://app.daytona.com/dashboard/billing/wallet). For current plan details, see [Daytona pricing](https://www.daytona.com/pricing).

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

Use `app.daytona.com` for this guide. The older dashboard at `app.daytona.io` is for Daytona v0. Daytona recommends v2 for new development and continues to document v0 for existing integrations that depend on it. See the [Daytona Python SDK guidance](https://www.daytona.com/docs/python-sdk) and the [v0 migration guide](https://www.daytona.com/docs/migrate-from-v0).

1. Open the [Daytona v2 dashboard](https://app.daytona.com). In the header, open the organization switcher and select the organization you want to use.
2. In the same header, click the current project name and select an existing project. Your organization's default project works for this check if you can create a project API key there.
3. Open [API Keys](https://app.daytona.com/dashboard/keys) and confirm the intended project is still selected in the header. Select **Create API Key** and name the key `arm64-install-check`.

Daytona binds each project API key to the project selected when you create it. In this guide, `DAYTONA_API_KEY` determines the project for both `curl` and the Python SDK. To switch projects in the terminal, load a key from the other project.

Select **Restricted**, then enable **Sandboxes → Write** and **Delete**. Read access is included automatically. These permissions cover sandbox creation, command execution, and cleanup. Create the key and copy its value.

![Daytona API key permissions with Restricted selected and Sandboxes Write and Delete enabled for creating, using, and deleting sandboxes.#center](/install-guides/_images/daytona/daytona-api-key-permissions.png "Enable sandbox Write and Delete permissions")

In your terminal, load `DAYTONA_API_KEY`, which the SDK reads when connecting. The prompt hides the key:

```bash
export DAYTONA_API_KEY="$(python -c 'import getpass; print(getpass.getpass("Daytona API key: "))')"
```

Paste the full token shown when you created the key and press Enter. Its value stays out of shell history. Keep this terminal open, and exclude the key from source files and screenshots.

Before listing regions, use the [current API key endpoint](https://www.daytona.com/docs/api-keys#get-current-api-key) to check which project the loaded key belongs to.

```bash
curl --fail --silent --show-error \
  --header "Authorization: Bearer $DAYTONA_API_KEY" \
  https://api.daytona.com/api-keys/current
```

In the JSON response, check that `context.org_name` and `context.project_name` match your dashboard selection. If they differ, load a key from the intended project and run the check again.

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

This example uses `us-east-iad-1` (N. Virginia). Confirm that the region has `available: true` in `regions.json`, then set it for the CPU catalog check and the Python example.

```bash
export DAYTONA_REGION="us-east-iad-1"
```

To check a different region, replace `us-east-iad-1` in the export command with the ID of another region marked `available: true` in `regions.json`. Run the export again, then run the same CPU catalog command.

Check which CPU architectures are available in the region you selected.

```bash
curl --fail --silent --show-error --get \
  --header "Authorization: Bearer $DAYTONA_API_KEY" \
  --data-urlencode "region_ids=$DAYTONA_REGION" \
  https://api.daytona.com/cpu-catalog \
  -o cpu-catalog.json
python -m json.tool cpu-catalog.json
```

In `arches`, find the `arm64` entry. Check that `available` is `true` and `region_ids` includes the region you selected. This excerpt from the N. Virginia response shows the relevant entry.

```json
{
  "arches": [
    {
      "id": "arm64",
      "available": true,
      "region_ids": ["us-east-iad-1"]
    }
  ]
}
```

Use your own response because availability can change. If Arm64 is unavailable, try another region and repeat the check. See [Daytona CPU availability](https://www.daytona.com/docs/linux-sandboxes/cpu-types#list-cpu-types).

Before running the Python example, check the selected region's entry in `regions.json`. If it supplies an `api_base_url`, export `DAYTONA_V2_API_URL` with that exact value. Otherwise, run `unset DAYTONA_V2_API_URL` to use the default endpoint.

## Create and verify an Arm64 sandbox

The example requests `cpu_arch="arm64"` and uses Daytona's default image, which supplied Linux and Python in the verified run. It runs the verification commands inside the sandbox and deletes it afterward.

Save the following code as `verify_daytona_arm64.py` in your `daytona-arm64` directory:

```python
import os

from daytona import Daytona


region = os.environ.get("DAYTONA_REGION", "")
if not region:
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

## Next steps

You can now use the Daytona Python SDK to run your own Python workloads in Arm64 Linux sandboxes. To configure sandbox images or manage files and processes, see the [Daytona Python SDK reference](https://www.daytona.com/docs/python-sdk).
