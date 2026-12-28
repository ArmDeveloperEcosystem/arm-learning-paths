---
### Title the install tools article with the name of the tool to be installed
### Include vendor name where appropriate
title: Chrome
description: Install Chrome on Arm Linux or Windows on Arm for development and web workflows.

### Optional additional search terms (one per line) to assist in finding the article
additional_search_terms:
- browser
- chrome

### Estimated completion time in minutes (please use integer multiple of 5)
minutes_to_complete: 10

author: Jason Andrews

### Link to official documentation
official_docs: https://support.google.com/chrome/

weight: 3                       # Defines page ordering. Must be 1 for first (or only) page.
tool_install: false             # Set to true to be listed in main selection page, else false
multi_install: false            # Set to true if first page of multi-page article, else false
multitool_install_part: true    # Set to true if a sub-page of a multi-page article, else false
layout: installtoolsall         # DO NOT MODIFY. Always true for tool install articles
---

The Chrome browser runs as an ARM64 application on Windows on Arm and is available for Arm Linux.

## Install Chrome on Linux

To install Chrome on Arm Linux:

{{< tabpane code=true >}}
  {{< tab header="Ubuntu 24.04" language="bash" >}}
sudo apt-get update
wget https://dl.google.com/linux/direct/google-chrome-stable_current_arm64.deb
sudo apt install -y ./google-chrome-stable_current_arm64.deb
  {{< /tab >}}
  {{< tab header="Amazon Linux 2023" language="bash" >}}
wget https://dl.google.com/linux/direct/google-chrome-stable_current_aarch64.rpm
sudo dnf install -y ./google-chrome-stable_current_aarch64.rpm
  {{< /tab >}}
{{< /tabpane >}}

## Install Chrome on Windows

To install Chrome on Windows on Arm:

1. Go to the [Chrome download page](https://www.google.com/chrome/?platform=win_arm64) and select **Download here**, then select **Accept and Install** to start the download.

2. Run the downloaded `ChromeSetup.exe` file.

3. Find and start Chrome from the applications menu.

## Verify your installation

On Arm Linux, run the following command to confirm Chrome is installed:

```bash
google-chrome --version
```

The output is similar to:

```output
Google Chrome 159.0.8154.112
```

On Windows on Arm, open Chrome and enter `chrome://version` in the address bar to confirm the version, or open **Task Manager** to verify that the Chrome process architecture is ARM64.

## Next steps

You can now use Chrome on Arm. 

To learn about implementing headless browser testing using Chrome and Puppeteer, see [Run headless browser tests with Puppeteer on Arm Linux](/learning-paths/servers-and-cloud-computing/puppeteer-headless-chrome/).