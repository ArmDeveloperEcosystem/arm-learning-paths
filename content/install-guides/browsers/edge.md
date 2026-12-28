---
### Title the install tools article with the name of the tool to be installed
### Include vendor name where appropriate
title: Edge
description: Use Microsoft Edge on Windows on Arm and review install options for the default browser on Arm devices.

### Optional additional search terms (one per line) to assist in finding the article
additional_search_terms:
- browser
- edge

### Estimated completion time in minutes (please use integer multiple of 5)
minutes_to_complete: 10

author: Jason Andrews

### Link to official documentation
official_docs: https://learn.microsoft.com/en-us/microsoft-edge/

weight: 5                       # Defines page ordering. Must be 1 for first (or only) page.
tool_install: false             # Set to true to be listed in main selection page, else false
multi_install: false            # Set to true if first page of multi-page article, else false
multitool_install_part: true    # Set to true if a sub-page of a multi-page article, else false
layout: installtoolsall         # DO NOT MODIFY. Always true for tool install articles
---

The Microsoft Edge browser runs as an ARM64 application on Windows on Arm. It is the default browser for Windows 11 on Arm and needs no separate installation.

Edge is not available for Arm Linux.

Visit the [Microsoft Edge download page](https://www.microsoft.com/en-us/edge/download) for additional install options.

{{% notice Linux support %}}
The Linux downloads are not for the Arm architecture.
{{% /notice %}}

## Verify your installation

On Windows on Arm, open Microsoft Edge and enter `edge://version` in the address bar to confirm the version, or open **Task Manager** to verify that the Microsoft Edge process architecture is ARM64.



