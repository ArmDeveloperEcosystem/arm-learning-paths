---
### Title the install tools article with the name of the tool to be installed
### Include vendor name where appropriate
title: Chromium
description: Install Chromium on Arm Linux or Windows on Arm for development and testing.

### Optional additional search terms (one per line) to assist in finding the article
additional_search_terms:
- browser
- chromium

### Estimated completion time in minutes (please use integer multiple of 5)
minutes_to_complete: 10

author: Jason Andrews

### Link to official documentation
official_docs: https://www.chromium.org/Home/
ecosystem_dashboard: https://developer.arm.com/ecosystem-dashboard/linux?package=Chromium

weight: 4                       # Defines page ordering. Must be 1 for first (or only) page.
tool_install: false             # Set to true to be listed in main selection page, else false
multi_install: false            # Set to true if first page of multi-page article, else false
multitool_install_part: true    # Set to true if a sub-page of a multi-page article, else false
layout: installtoolsall         # DO NOT MODIFY. Always true for tool install articles
---

The Chromium browser runs as an ARM64 application on Windows on Arm and is available on Arm Linux distributions.

{{% notice Account sync %}}
Google API keys are missing from Chromium, so you will not be able to sync information with your Google account.
{{% /notice %}}

## Install Chromium on Linux

The best way to install Chromium on Arm Linux is to use the package manager for your distribution.

To install Chromium on Linux:

{{< tabpane code=true >}}
  {{< tab header="Ubuntu" language="bash">}}
sudo snap install chromium
  {{< /tab >}}
  {{< tab header="Debian" language="bash">}}
sudo apt update
sudo apt install chromium -y
  {{< /tab >}}
  {{< tab header="Fedora" language="bash">}}
sudo dnf install chromium -y
  {{< /tab >}}
{{< /tabpane >}}

On Ubuntu, Chromium is distributed as a Snap from the [Canonical Snap Store](https://snapcraft.io/).

## Install Chromium on Windows

Official Chromium continuous snapshot builds for Windows on Arm are hosted in Google's [Chromium Windows ARM64 snapshots](https://commondatastorage.googleapis.com/chromium-browser-snapshots/index.html?prefix=Win_Arm64/) storage bucket.

To download and install the latest ARM64 `mini_installer.exe` using PowerShell:

1. Download the latest `mini_installer.exe` build using the `LAST_CHANGE` revision file:

   ```powershell
   $rev = (Invoke-RestMethod "https://commondatastorage.googleapis.com/chromium-browser-snapshots/Win_Arm64/LAST_CHANGE").Trim()
   Invoke-WebRequest "https://commondatastorage.googleapis.com/chromium-browser-snapshots/Win_Arm64/$rev/mini_installer.exe" -OutFile "mini_installer.exe"
   ```

2. Run the downloaded `mini_installer.exe`:

   ```powershell
   .\mini_installer.exe
   ```

   The install is silent, so you won't see a setup window, but Chromium is installed in the background.

3. Find and start Chromium from the applications menu.

{{% notice Note %}}
- Chromium on Windows on Arm does not update itself, so you need to download and run a newer `mini_installer.exe` to update.
- Certain types of videos don't play with Chromium. Video support is more limited than browsers that include DRM.
{{% /notice %}}

## Verify your installation

On Arm Linux, run the following command to confirm Chromium is installed:

```bash
chromium --version
```

The output is similar to:

```output
Chromium 159.0.8154.112
```

On Windows on Arm, open Chromium and enter `chrome://version` in the address bar to confirm the version, or open **Task Manager** to verify that the Chromium process architecture is ARM64.
