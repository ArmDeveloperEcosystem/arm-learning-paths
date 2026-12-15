---
title: Daytona
description: Install the Daytona Python SDK, configure cloud access, and verify that Python runs in a 64-bit Arm Linux sandbox.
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
additional_search_terms:
- python
- python sdk
- sandbox
- arm64
- aarch64
- api key
---

[Daytona](https://www.daytona.com/docs) provides isolated cloud environments called sandboxes for running code and testing applications. You can use its Python SDK to create a sandbox, run commands in it, and delete it when you're done.

You'll install the SDK on your development computer and use it to request a remote 64-bit Arm Linux sandbox. Inside the sandbox, you'll check the operating system, Python version, and CPU architecture. You can run the example from a development computer with a different CPU architecture.

## Before you begin

These steps were tested on the following systems:

- A Mac with Apple silicon running macOS
- An Arm Linux system (`aarch64`) running Ubuntu 24.04 LTS

Run the setup commands in Bash or Zsh on your development computer.

Before continuing, check that you have the following prerequisites:

- Python 3.10 or later, with `pip` and virtual environment support
- `curl` and internet access to PyPI and Daytona
- A [Daytona account](https://app.daytona.com) with Linux sandbox access and available credits
- Permission to create project API keys and manage sandboxes

If you sign up for the Daytona Starter plan, you get a one-time $200 compute credit with no credit card required. Running a sandbox uses the credits of the selected organization. Before you start, check the remaining [Daytona Wallet](https://app.daytona.com/dashboard/billing/wallet) balance of the organization. For current plan details, see [Daytona pricing](https://www.daytona.com/pricing).

Check that your local Python version is 3.10 or later:

```bash
python3 --version
```

If it reports an older version, install a supported version from [Python downloads](https://www.python.org/downloads/) before continuing. If needed, replace `python3` in commands with its versioned command, such as `python3.12`. This install guide was tested with Python 3.12.

## Install and verify the Python SDK

A virtual environment keeps the SDK dependencies separate from other Python projects. Create a working directory and activate the environment:

```bash
mkdir -p daytona-arm64
cd daytona-arm64
python3 -m venv .venv
source .venv/bin/activate
```

{{% notice Note %}}
The following command installs SDK version `2.7.0`. For other versions, check [Daytona releases](https://pypi.org/project/daytona/#history) and API compatibility.
{{% /notice %}}

```bash
python -m pip install "daytona==2.7.0"
```

Confirm that Python can import the Daytona client and report the installed package version:

```bash
python -c 'from daytona import Daytona; from importlib.metadata import version; print("Daytona SDK:", version("daytona"))'
```

The output is similar to:

```output
Daytona SDK: 2.7.0
```

Next, configure cloud access from the same terminal.

## Configure a project and API key

Use `app.daytona.com` for configuring a project and API key. 

{{% notice Note %}}
The older dashboard at `app.daytona.io` is for Daytona v0. Daytona recommends v2 for new development and continues to document v0 for existing integrations that depend on it. For more information, see the [Daytona Python SDK guidance](https://www.daytona.com/docs/python-sdk) and the [v0 migration guide](https://www.daytona.com/docs/migrate-from-v0).
{{% /notice %}}

To create an API key in Daytona v2:

1. Open the [Daytona v2 dashboard](https://app.daytona.com). 
2. In the header, open the organization switcher and select the organization that you want to use.
3. In the same header, select the current project name and select an existing project. You can use the default project for your organization if you can create a project API key there.
4. Open [API Keys](https://app.daytona.com/dashboard/keys) and confirm that the intended project is still selected in the header.
5. Select **Create API Key** and name the key `arm64-install-check`.
6. Select **Restricted**, then enable **Write** and **Delete** permissions for **Sandboxes**. Read access is included automatically. These permissions cover sandbox creation, command execution, and cleanup. 
7. Create the key and copy its value.

![Daytona API key permissions with Restricted selected and Sandboxes Write and Delete enabled for creating, using, and deleting sandboxes.#center](/install-guides/_images/daytona/daytona-api-key-permissions.png "Enable sandbox Write and Delete permissions")

Daytona binds each project API key to the selected project when you create it. `DAYTONA_API_KEY` determines the project for both `curl` and the Python SDK. To switch projects in the terminal, load a key from the other project. 

In your terminal, load `DAYTONA_API_KEY`, which the SDK reads when connecting. The prompt hides the key:

```bash
export DAYTONA_API_KEY="$(python -c 'import getpass; print(getpass.getpass("Daytona API key: "))')"
```

Paste the full token that was shown when you created the key. Then, press **Enter**. The token stays out of shell history. Keep this terminal open, and exclude the key from source files and screenshots.

Use the [current API key endpoint](https://www.daytona.com/docs/api-keys#get-current-api-key) to check which project the loaded key belongs to:

```bash
curl --fail --silent --show-error \
  --header "Authorization: Bearer $DAYTONA_API_KEY" \
  https://api.daytona.com/api-keys/current
```

In the JSON response, check that `context.org_name` and `context.project_name` match your dashboard selection. If they differ, load a key from the intended project and run the check again.

## Select a region that supports 64-bit Arm

Choose a region that's available to your organization, then check its 64-bit Arm capacity.

List the available regions:

```bash
curl --fail --silent --show-error \
  --header "Authorization: Bearer $DAYTONA_API_KEY" \
  https://api.daytona.com/regions \
  -o regions.json
python -m json.tool regions.json
```

Confirm that the region of your choice has `available: true` in `regions.json`. Then, set the region. The following command sets the region as `us-east-iad-1` (N. Virginia):

```bash
export DAYTONA_REGION="us-east-iad-1"
```

To set a different region, replace `us-east-iad-1` in the export command. Use the ID of another region that's marked `available: true` in `regions.json`. 

Check the entry of the selected region in `regions.json` for an `api_base_url`. If the region supplies an `api_base_url`, export `DAYTONA_V2_API_URL` with that value. The following command sets the `api_base_url` that's supplied for `us-east-iad-1`:

```bash
export DAYTONA_V2_API_URL="https://api.us-east.daytona.com"
```

If there's no `api_base_url` for your selected region, run `unset DAYTONA_V2_API_URL` to use the default endpoint.

After setting a region and a URL, check which CPU architectures are available in the region:

```bash
curl --fail --silent --show-error --get \
  --header "Authorization: Bearer $DAYTONA_API_KEY" \
  --data-urlencode "region_ids=$DAYTONA_REGION" \
  https://api.daytona.com/cpu-catalog \
  -o cpu-catalog.json
python -m json.tool cpu-catalog.json
```

In `arches`, find the `arm64` entry. Check that `available` is `true` and `region_ids` includes the region that you selected. 

The following excerpt from the response for `us-east-iad-1` shows the relevant entry:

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

If `arm64` is unavailable, try another region and repeat the check. For more information, see [Daytona CPU availability](https://www.daytona.com/docs/linux-sandboxes/cpu-types#list-cpu-types).


## Verify installation by creating a 64-bit Arm sandbox

You'll run a Python script that requests `cpu_arch="arm64"` and uses the default Daytona image. The image includes Linux and Python. The script runs the verification commands inside the sandbox and deletes it afterwards.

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

The output is similar to:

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

The sandbox ID and the Python version of the default image might vary.

Confirm that both `Guest kernel architecture` and `Python architecture` show `aarch64` or `arm64`. This verifies that Python and shell commands ran in the 64-bit Arm sandbox.

## Clean up

The script attempts to delete the sandbox even if verification fails. It also requests automatic deletion after five minutes.

Confirm in the dashboard that the printed sandbox ID is no longer active. If your terminal closed or a request failed, inspect the project sandbox list. Delete any resource that's left by this run.

Clear the shell variables and leave the virtual environment:

```bash
unset DAYTONA_API_KEY DAYTONA_REGION DAYTONA_V2_API_URL
deactivate
```

Revoke the API key if you created it only for verifying the installation.

## Next steps

You can now use the Daytona Python SDK to run your own Python workloads in 64-bit Arm Linux sandboxes.

To configure sandbox images or manage files and processes, see the [Daytona Python SDK reference](https://www.daytona.com/docs/python-sdk).
