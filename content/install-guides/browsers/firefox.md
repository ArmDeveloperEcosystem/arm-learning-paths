---
### Title the install tools article with the name of the tool to be installed
### Include vendor name where appropriate
title: Firefox
description: Install Firefox on Arm Linux or Windows on Arm for development and testing on Arm platforms.

### Optional additional search terms (one per line) to assist in finding the article
additional_search_terms:
- browser
- firefox

### Estimated completion time in minutes (please use integer multiple of 5)
minutes_to_complete: 10

author: Jason Andrews

### Link to official documentation
official_docs: https://support.mozilla.org/en-US/products/firefox/

weight: 6                       # Defines page ordering. Must be 1 for first (or only) page.
tool_install: false             # Set to true to be listed in main selection page, else false
multi_install: false            # Set to true if first page of multi-page article, else false
multitool_install_part: true    # Set to true if a sub-page of a multi-page article, else false
layout: installtoolsall         # DO NOT MODIFY. Always true for tool install articles
---

Firefox runs as an ARM64 application on Windows on Arm and is available on Arm Linux distributions.

Visit the [Firefox download page](https://www.firefox.com/download/all/) to obtain packages for various operating systems.

## Install Firefox on Linux

Mozilla provides an official install script for Linux that detects your Arm Linux architecture and distribution, then configures the appropriate package repository or fallback package format (such as APT, RPM, Flatpak, Snap, or a tarball).

To install Firefox using Mozilla's official install script, run:

```bash
curl 'https://linux.firefox.com' | sh
```

You can also install Firefox using the package manager for your distribution:

{{< tabpane code=true >}}
  {{< tab header="Ubuntu" language="bash">}}
sudo snap install firefox
  {{< /tab >}}
  {{< tab header="Debian" language="bash">}}
sudo apt update
sudo apt install firefox-esr
  {{< /tab >}}
  {{< tab header="Fedora" language="bash">}}
sudo dnf install firefox
  {{< /tab >}}
{{< /tabpane >}}

For more ways to install Firefox on Linux, see [Install Firefox on Linux](https://support.mozilla.org/en-US/kb/install-firefox-linux).

## Install Firefox on Windows

To install Firefox on Windows on Arm:

1. Go to the [Firefox download page](https://www.firefox.com/download/all/) and select the **Windows ARM64/AArch64** installer.

2. Select **Download Now**.

3. Run the downloaded `.exe` file.

4. Find and start Firefox from the applications menu.

## Verify your installation

On Arm Linux, run the following command to confirm Firefox is installed:

```bash
firefox --version
```

The output is similar to:

```output
Mozilla Firefox 162.0.2
```

On Windows on Arm, open Firefox and enter `about:support` in the address bar to confirm the version, or open **Task Manager** to verify that the Firefox process architecture is ARM64.

### Ubuntu APT downgrade error when switching from the Firefox Snap

If you previously had the Firefox Snap installed on Ubuntu and see `E: Packages were downgraded and -y was used without --allow-downgrades` then remove the transitional package and complete the installation:

```bash
sudo apt remove firefox
sudo apt install -y firefox
```

