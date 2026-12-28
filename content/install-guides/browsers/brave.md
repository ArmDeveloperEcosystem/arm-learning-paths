---
### Title the install tools article with the name of the tool to be installed
### Include vendor name where appropriate
title: Brave
description: Install Brave on Arm Linux or Windows on Arm for development and web testing on Arm platforms.

### Optional additional search terms (one per line) to assist in finding the article
additional_search_terms:
- browser
- brave

### Estimated completion time in minutes (please use integer multiple of 5)
minutes_to_complete: 10

author: Jason Andrews

### Link to official documentation
official_docs: https://support.brave.com/hc/en-us/categories/360001053032-Desktop-Browser
ecosystem_dashboard: https://developer.arm.com/ecosystem-dashboard/windows?package=Brave

weight: 2                       # Defines page ordering. Must be 1 for first (or only) page.
tool_install: false             # Set to true to be listed in main selection page, else false
multi_install: false            # Set to true if first page of multi-page article, else false
multitool_install_part: true    # Set to true if a sub-page of a multi-page article, else false
layout: installtoolsall         # DO NOT MODIFY. Always true for tool install articles
---

The Brave browser runs as an ARM64 application on Windows on Arm and is available on Arm Linux distributions.

## Install Brave on Linux

There are two options to install Brave on Linux.

To install Brave with a single command:

```bash
curl -fsS https://dl.brave.com/install.sh | sh
```

To install Brave using the Linux package manager:

{{< tabpane code=true >}}
  {{< tab header="Ubuntu/Debian" language="bash">}}
sudo apt install curl
sudo curl -fsSLo /usr/share/keyrings/brave-browser-archive-keyring.gpg https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/brave-browser-archive-keyring.gpg] https://brave-browser-apt-release.s3.brave.com/ stable main"|sudo tee /etc/apt/sources.list.d/brave-browser-release.list
sudo apt update
sudo apt install brave-browser -y
  {{< /tab >}}
  {{< tab header="Fedora" language="bash">}}
sudo dnf install dnf-plugins-core
sudo dnf config-manager --add-repo https://brave-browser-rpm-release.s3.brave.com/brave-browser.repo
sudo rpm --import https://brave-browser-rpm-release.s3.brave.com/brave-core.asc
sudo dnf install brave-browser
  {{< /tab >}}
{{< /tabpane >}}

For more ways to install Brave on Linux, see [Installing Brave on Linux](https://brave.com/linux/).

## Install Brave on Windows

Brave runs as an ARM64 application on Windows on Arm. If you visit the [Brave website](https://www.brave.com) and download from a Windows on Arm computer, you get the ARM64 installer.

Additional Brave releases for Windows on Arm are available in the [Brave browser GitHub repository](https://github.com/brave/brave-browser).

To download the offline installer, use the files with `Standalone` in the name.

To install Brave on Windows on Arm:

1. Select the latest release from the **Releases** section.

2. Find and download the offline install file `BraveBrowserStandaloneSetupArm64.exe`.

3. Run the install file to install the browser.

4. Find and start Brave from the applications menu.

{{% notice Online installer %}}
If you want a smaller initial download, use the online installer (`BraveBrowserSetupArm64.exe`). Unlike the `Standalone` installer—which bundles the full browser for offline use—the online installer is a small stub that downloads the remaining browser files over the internet during setup.
{{% /notice %}}

## Verify your installation

On Arm Linux, run the following command to confirm Brave is installed:

```bash
brave-browser --version
```

The output is similar to:

```output
Brave Browser 159.1.101.68
```

On Windows on Arm, open Brave and enter `brave://version` in the address bar to confirm the version, or open **Task Manager** to verify that the Brave process architecture is ARM64.



