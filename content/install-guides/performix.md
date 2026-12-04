---
title: Arm Performix
description: Install Arm Performix on a desktop host and connect to remote Arm Linux targets for graphical performance profiling with hardware counters.

additional_search_terms:
  - performix
  - performance
  - profiling
  - analysis
  - neoverse
  - optimization
  - perf
  - top-down

minutes_to_complete: 30

author:
  - Pareena Verma
  - Jai Adam Schrem

### Link to official documentation
official_docs: https://developer.arm.com/documentation/110163/latest

weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

Arm Performix is a desktop application that simplifies hardware-specific optimization by offering curated analysis pathways for performance-critical factors in applications, libraries, runtimes, and source code. Its capabilities include:

- Performance profiling using hardware performance monitoring counters
- Top-down methodology analysis for identifying performance bottlenecks
- System-wide and per-process profiling
- SSH-based remote target connections with optional support for jump nodes (also known as bastions)

## Supported host and target platforms 

The Arm Performix desktop application supports the following host platforms:

- Windows: Windows 10 or later on Arm64 or x64 architecture
- macOS: macOS on Arm64 (Apple Silicon) or x64 architecture
- Linux: Debian-based distribution on Arm64 or x64 architecture

You also need a target system on which to profile your application or workload. The following target platforms are supported:

- Linux with Arm64 architecture: Full support for Amazon Linux 2023, Ubuntu 22.04, or Ubuntu 24.04
- Windows with Arm64 architecture: Partial support - Code Hotspots recipe only
- Linux with x64 architecture: Partial support - Code Hotspots recipe only

## Download and install Arm Performix

Arm Performix is distributed as platform-specific installer packages.
The installation includes the GUI, the CLI tool (`apx`) and an MCP server.

### Install Arm Performix on a Windows host

Download the Windows installer package for your architecture from the [Arm Performix download page](https://developer.arm.com/servers-and-cloud-computing/arm-performix).

Alternatively, download using PowerShell. The following commands require PowerShell and don't work in the Windows Command Prompt (CMD):

{{< tabpane code=true >}}
{{< tab header="Arm64" >}}
curl -o ArmPerformix-windows-arm64.exe https://artifacts.tools.arm.com/arm-performix/app/latest/windows/arm64/ArmPerformix-windows-arm64.exe
{{< /tab >}}
{{< tab header="x64" >}}
curl -o ArmPerformix-windows-x64.exe https://artifacts.tools.arm.com/arm-performix/app/latest/windows/x64/ArmPerformix-windows-x64.exe
{{< /tab >}}
{{< /tabpane >}}

After downloading the `.exe` file, locate the file in your Downloads folder and double-click it to start the installation wizard.

Complete the following steps:

1. Review the License Agreement and select **I Agree**.
2. Choose whether to install Arm Performix for all users or just yourself, then select **Next**.
3. If you choose **Anyone who uses this computer (all users)**, a User Access Control dialog opens. Enter an administrator username and password, then select **Yes**.
4. Choose the installation directory. You can accept the default or select **Browse** to choose a different location.
5. Select **Install**.
6. When the installation finishes, select **Finish** to close the wizard.

### Install Arm Performix on a Linux host

Download the Linux installer package for your architecture from the [Arm Performix download page](https://developer.arm.com/servers-and-cloud-computing/arm-performix).

Alternatively, download using `wget`:

{{< tabpane code=true >}}
{{< tab header="Arm64" >}}
wget -P $HOME https://artifacts.tools.arm.com/arm-performix/app/latest/linux/arm64/ArmPerformix-linux-arm64.deb
{{< /tab >}}
{{< tab header="x64" >}}
wget -P $HOME https://artifacts.tools.arm.com/arm-performix/app/latest/linux/x64/ArmPerformix-linux-amd64.deb
{{< /tab >}}
{{< /tabpane >}}

After downloading the `.deb` file, navigate to the directory where you downloaded it:

```bash
cd $HOME
```

Update the package list:

```bash
sudo apt update
```

Install the package:

{{< tabpane code=true >}}
{{< tab header="Arm64" >}}
sudo dpkg -i ArmPerformix-linux-arm64.deb
{{< /tab >}}
{{< tab header="x64" >}}
sudo dpkg -i ArmPerformix-linux-amd64.deb
{{< /tab >}}
{{< /tabpane >}}

The `dpkg` command might report missing dependency errors. 

Run the following command to automatically fetch and install any missing dependencies:

```bash
sudo apt-get install -f
```

Navigate to the Arm Performix installation directory:

```bash
cd "/opt/Arm Performix/assets/apx/"
```

Verify the installation by checking the version:

```bash
./apx version
```

The output shows the installed version number:

```output
Daemon process started; to stop call `apx daemon stop`.
Arm Performix CLI version: 1.20.0
Arm Performix daemon version: 1.20.0
```

### Install Arm Performix on a macOS host

Download the macOS installer package for your architecture from the [Arm Performix download page](https://developer.arm.com/servers-and-cloud-computing/arm-performix).

Alternatively, download using `curl`:

{{< tabpane code=true >}}
{{< tab header="Arm64" >}}
curl -Lo ArmPerformix-darwin-arm64.pkg https://artifacts.tools.arm.com/arm-performix/app/latest/darwin/arm64/ArmPerformix-darwin-arm64.pkg
{{< /tab >}}
{{< tab header="x64" >}}
curl -Lo ArmPerformix-darwin-x64.pkg https://artifacts.tools.arm.com/arm-performix/app/latest/darwin/x64/ArmPerformix-darwin-x64.pkg
{{< /tab >}}
{{< /tabpane >}}

After downloading the `.pkg` file, navigate to the directory where you downloaded it and double-click the file to start the installer.

Complete the following steps:

1. Review the license agreement and select **Agree**.
2. Choose the installation destination. By default, Arm Performix installs on your system drive.
3. Select **Install** and enter your macOS administrator password when prompted.
4. Wait while the installer copies the files. When the installation finishes, select **Close** to exit the installer.

**Install with Homebrew**

If you use [Homebrew](https://brew.sh/), you can use it to install Arm Performix:

```console
brew install --cask arm-performix
```

Enter your macOS administrator password when prompted. Homebrew runs the installer and adds the `apx` binary to your search path.

The output confirms the installation:

```output
installer: Package name is Arm Performix
installer: Installing at base path /
installer: The install was successful.
==> Linking Binary 'apx' to '/opt/homebrew/bin/apx'
🍺  arm-performix was successfully installed!
```

## Use the Arm Performix CLI

The CLI is useful when you prefer command-line workflows, rather than GUI or MCP-driven workflows.

The `apx` command-line tool is installed automatically, and you can find the binary at the following locations on your host:

{{< tabpane-normal >}}
  {{< tab header="Linux" >}}
On Linux, you can find it at:

```bash
/opt/Arm\ Performix/assets/apx/apx
```

For convenience in the current shell session, add it to your `PATH` or create an alias:

```bash
export PATH="/opt/Arm Performix/assets/apx:$PATH"
```
  {{< /tab >}}
  {{< tab header="Windows" >}}
On Windows, the default install location depends on the installation scope that you chose during setup:

- For a single-user install: `C:\Users\<username>\AppData\Local\Programs\Arm Performix`
- For an all-users install: `C:\Program Files\Arm Performix`

Relative to the install location, the `apx` binary is at `\assets\apx\apx.exe`. For example, an all-users install places it at:

```text
C:\Program Files\Arm Performix\assets\apx\apx.exe
```

For convenience in the current PowerShell session, add it to your `Path`. The following example uses the all-users install path:

```powershell
$env:Path += ";C:\Program Files\Arm Performix\assets\apx"
```

If you installed Arm Performix for a single user, replace `C:\Program Files\Arm Performix` with `C:\Users\<username>\AppData\Local\Programs\Arm Performix`.
  {{< /tab >}}
  {{< tab header="macOS" >}}
If you installed Arm Performix using Homebrew, `apx` is already linked into your `PATH` (for example, `/opt/homebrew/bin/apx`).

If you used the `.pkg` installer, you can find it at:

```bash
/Applications/Arm\ Performix.app/Contents/assets/apx/apx
```

For convenience in the current shell session, add it to your `PATH` or create an alias:

```bash
export PATH="/Applications/Arm Performix.app/Contents/assets/apx:$PATH"
```
  {{< /tab >}}
{{< /tabpane-normal >}}

Use the CLI help for command-line usage, or for more detailed information see the [Arm Performix User Guide](https://developer.arm.com/documentation/110163/latest/):

```console
apx --help
```

## Uninstall Arm Performix

To remove Arm Performix from your system, use the appropriate method for your platform:

* For Windows, open **Settings** > **Apps**, find **Arm Performix**, and select **Uninstall**.
* For macOS, drag the Arm Performix application from **Applications** to the **Trash**, or if you installed with Homebrew, run `brew uninstall --cask arm-performix`.
* For Linux, remove the package:

```bash
sudo apt remove arm-performix
```

## Next steps

After completing these installation steps, you can launch the GUI or CLI to get started.

For further guidance on using Arm Performix, including connecting to your target for the first time or setting up the MCP server to use Arm Performix with an AI agent, see the [Arm Performix User Guide](https://developer.arm.com/documentation/110163/latest/).

To get started with profiling using Arm Performix, see the Learning Path [Optimize a sample C++ application on an Arm-based server with Arm Performix](/learning-paths/servers-and-cloud-computing/performix-get-started/).