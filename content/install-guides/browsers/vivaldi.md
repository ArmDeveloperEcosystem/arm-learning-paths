---
### Title the install tools article with the name of the tool to be installed
### Include vendor name where appropriate
title: Vivaldi
description: Install Vivaldi on Arm Linux or Windows on Arm for development and web workflows.

### Optional additional search terms (one per line) to assist in finding the article
additional_search_terms:
- browser
- vivaldi

### Estimated completion time in minutes (please use integer multiple of 5)
minutes_to_complete: 10

author: Jason Andrews

### Link to official documentation
official_docs: https://help.vivaldi.com/desktop/

weight: 7                       # Defines page ordering. Must be 1 for first (or only) page.
tool_install: false             # Set to true to be listed in main selection page, else false
multi_install: false            # Set to true if first page of multi-page article, else false
multitool_install_part: true    # Set to true if a sub-page of a multi-page article, else false
layout: installtoolsall         # DO NOT MODIFY. Always true for tool install articles
---

Vivaldi is available for Arm Linux and Windows on Arm.

## Install Vivaldi on Linux

1. Download a `.deb` file (Ubuntu or Debian) or an `.rpm` file (Fedora) for arm64 from the [Vivaldi download page](https://vivaldi.com/download/).

2. Run the package manager in the directory where you downloaded the file:

{{< tabpane code=true >}}
  {{< tab header="Ubuntu/Debian" language="bash">}}
sudo apt-get -y install ./vivaldi*.deb
  {{< /tab >}}
  {{< tab header="Fedora" language="bash">}}
sudo dnf --nogpgcheck -y install ./vivaldi*.rpm
  {{< /tab >}}
{{< /tabpane >}}

To install Vivaldi from the command line, run:

{{< tabpane code=true >}}
  {{< tab header="Ubuntu/Debian" language="bash">}}
wget -qO- https://repo.vivaldi.com/archive/linux_signing_key.pub | gpg --dearmor | sudo dd of=/usr/share/keyrings/vivaldi-browser.gpg
echo "deb [signed-by=/usr/share/keyrings/vivaldi-browser.gpg arch=$(dpkg --print-architecture)] https://repo.vivaldi.com/archive/deb/ stable main" | sudo dd of=/etc/apt/sources.list.d/vivaldi-archive.list
sudo apt update && sudo apt install vivaldi-stable -y
  {{< /tab >}}
  {{< tab header="Fedora" language="bash">}}
sudo dnf install dnf-utils -y
sudo dnf config-manager --add-repo https://repo.vivaldi.com/archive/vivaldi-fedora.repo
sudo dnf install vivaldi-stable -y
  {{< /tab >}}
{{< /tabpane >}}


## Install Vivaldi on Windows

The stable release of Vivaldi runs as an ARM64 application on Windows on Arm.

To install Vivaldi on Windows on Arm:

1. Go to the [Vivaldi download page](https://vivaldi.com/download/) and select **Download for Windows**.

2. Run the downloaded `.exe` file.

3. Find and start Vivaldi from the applications menu.

## Verify your installation

On Arm Linux, run the following command to confirm Vivaldi is installed:

```bash
vivaldi --version
```

The output is similar to:

```output
Vivaldi 8.3.4191.64 stable
```

On Windows on Arm, open Vivaldi and enter `vivaldi://about` in the address bar to confirm the version, or open **Task Manager** to verify that the Vivaldi process architecture is ARM64.
