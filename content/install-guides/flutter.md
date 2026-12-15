---
title: Flutter
description: Install the Flutter SDK from Git on Arm Linux (Debian and Ubuntu) and verify the toolchain by building a Linux application.
draft: true

additional_search_terms:
- flutter
- dart
- linux
- desktop
- gtk

minutes_to_complete: 15
official_docs: https://docs.flutter.dev/get-started/install/linux/desktop
author: Jason Andrews

weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

[Flutter](https://flutter.dev/) is an open-source software development kit (SDK) for building multi-platform applications from a single Dart codebase. Flutter officially supports Arm (`aarch64`) Linux as both a development host and a build target on Debian 10 through 13 and Ubuntu 20.04 through 24.04 Long Term Support (LTS). You can also use the same steps in this install guide on Ubuntu 26.04 LTS.

Flutter doesn't provide a prebuilt binary archive for Arm Linux. The `tar.xz` bundles on the [Flutter manual installation page](https://docs.flutter.dev/install/manual) are not compiled for Arm. On Arm Linux, you install Flutter from source by cloning the official Git repository. The first time you run `flutter` or `flutter doctor`, the command-line interface (CLI) detects the host architecture and downloads the `linux-arm64` Dart SDK and engine artifacts automatically.

## Before you begin

Confirm that you're using a 64-bit Arm Linux system:

```bash
uname -m
```

The expected output is:

```output
aarch64
```

Install the core Flutter dependencies and Linux desktop build tools on Debian or Ubuntu with `apt-get`:

```bash
sudo apt-get update -y && sudo apt-get install -y \
  curl \
  file \
  git \
  unzip \
  xz-utils \
  zip \
  libglu1-mesa \
  clang \
  cmake \
  ninja-build \
  pkg-config \
  libgtk-3-dev
```

These packages cover the core CLI, SDK utilities, and Linux build tools. 

## Install Flutter from Git

You'll install Flutter by cloning the `stable` branch of the official repository and adding its `bin` directory to your `PATH`.

{{% notice Note %}}
The following commands clone the `stable` branch, which installs the latest stable Flutter release. To check available releases or switch to a specific version tag, see the [Flutter SDK archive](https://docs.flutter.dev/install/archive) or [Flutter tags on GitHub](https://github.com/flutter/flutter/tags).
{{% /notice %}}

Create an installation directory and clone the Flutter repository:

```bash
git clone https://github.com/flutter/flutter.git -b stable ~/flutter
```

Add the Flutter `bin` directory to your `PATH` in `~/.bashrc` and reload your shell configuration:

```bash
echo 'export PATH="$HOME/flutter/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

## Verify the installation

Run `flutter doctor` to trigger the 64-bit Arm SDK bootstrap and check your environment:

```bash
flutter doctor
```

On the first run, the Flutter CLI detects `aarch64` and downloads the `linux-arm64` Dart SDK and engine binaries. The output is similar to:

```output
Downloading Linux arm64 Dart SDK from Flutter engine 95122026668d749d712dbdb069255e7385e5029f...
  % Total    % Received % Xferd  Average Speed  Time    Time    Time   Current
                                 Dload  Upload  Total   Spent   Left   Speed
100 251.6M 100 251.6M   0      0 30.58M      0   00:08   00:08         32.53M
Building flutter tool...
Got dependencies.
[1/10] Material Fonts                                            (2.3MB in 0.4s)
[2/10] Gradle Wrapper                                            (0.1MB in 0.0s)
[3/10] Flutter SDK
  ├─ [1/5] sky_engine                                            (1.6MB in 0.1s)
  ├─ [2/5] flutter_gpu                                           (0.1MB in 0.0s)
  ├─ [3/5] flutter_patched_sdk                                   (4.0MB in 0.2s)
  ├─ [4/5] flutter_patched_sdk_product                           (4.0MB in 0.2s)
  └─ [5/5] linux-arm64                                          (36.6MB in 1.1s)
[10/10] linux-arm64/font-subset                                  (0.7MB in 0.1s)
Doctor summary (to see all details, run flutter doctor -v):
[✓] Flutter (Channel stable, 3.50.3, on Ubuntu 26.04.1 LTS 6.12.93-android16-6-g3a7d1771d492-ab16496487-4k, locale C.UTF-8)
[✗] Android toolchain - develop for Android devices
    ✗ cmdline-tools component is missing.
      Try installing or updating Android Studio.
      Alternatively, download the tools from https://developer.android.com/studio#command-line-tools-only and make sure to set the
      ANDROID_HOME environment variable.
      See https://developer.android.com/studio/command-line for more details.
[✗] Chrome - develop for the web (Cannot find Chrome executable at google-chrome)
    ! Cannot find Chrome. Try setting CHROME_EXECUTABLE to a Chrome executable.
[✓] Linux toolchain - develop for Linux desktop
    ! Unable to access driver information using 'eglinfo'.
      It is likely available from your distribution (e.g.: apt install mesa-utils)
[✓] Connected device (1 available)
[✓] Network resources

! Doctor found issues in 2 categories.
```

Confirm that both `Flutter` and `Linux toolchain - develop for Linux desktop` show a checkmark. The `Android toolchain` and `Chrome` entries are only needed if you target Android or web applications. 

Check the installed Flutter and Dart versions:

```bash
flutter --version
dart --version
```

The output is similar to:

```output
Flutter 3.50.3 • channel stable • https://github.com/flutter/flutter.git
Framework • revision 493b58a7f9 (5 days ago) • 2026-12-10 11:52:49 -0800
Engine • hash c2f14115add05f48beb96e5b5fbd13086b6e8dd7 (revision 9512202666) (5 days ago) • 2026-12-10 00:27:21.000Z
Tools • Dart 3.14.3 • DevTools 2.61.0
Dart SDK version: 3.14.3 (stable) (Tue Dec 8 00:01:08 2026 -0800) on "linux_arm64"
```

Confirm that the Dart SDK line reports `on "linux_arm64"`.

Confirm that the Linux build toolchain works end to end by creating and compiling Flutter's starter application. 

```bash
flutter create hello_arm64
cd hello_arm64
flutter build linux --release
```

The output is similar to:

```output
Creating project hello_arm64...
Got dependencies in `hello_arm64`.
Wrote 131 files.

All done!
You can find general documentation for Flutter at: https://docs.flutter.dev/
Detailed API documentation is available at: https://api.flutter.dev/
If you prefer video documentation, consider: https://www.youtube.com/c/flutterdev

In order to run your application, type:

  $ cd hello_arm64
  $ flutter run

Your application code is in hello_arm64/lib/main.dart.

[1/1] Linux SDK
  ├─ [1/3] linux-arm64-debug/linux-arm64-flutter-gtk            (17.0MB in 1.0s)
  ├─ [2/3] linux-arm64-profile/linux-arm64-flutter-gtk           (9.0MB in 0.3s)
  └─ [3/3] linux-arm64-release/linux-arm64-flutter-gtk           (8.3MB in 0.3s)
Building Linux application...                                           
✓ Built build/linux/arm64/release/bundle/hello_arm64
```

The compiled executable is created at `build/linux/arm64/release/bundle/hello_arm64`. Check the binary format with `file` to confirm it targets 64-bit Arm Linux:

```bash
file build/linux/arm64/release/bundle/hello_arm64
```

The output is similar to:

```output
build/linux/arm64/release/bundle/hello_arm64: ELF 64-bit LSB pie executable, ARM aarch64, version 1 (SYSV), dynamically linked, interpreter /lib/ld-linux-aarch64.so.1, BuildID[sha1]=193cbc62234593a4b9ac3d01199a377e7eb60996, for GNU/Linux 3.7.0, not stripped
```

Confirm that the output reports a 64-bit Executable and Linkable Format (ELF) binary for `ARM aarch64`.

If you have a Linux desktop session, you can also run the compiled application to confirm it opens a window:

```bash
./build/linux/arm64/release/bundle/hello_arm64
```

The starter application opens a **Flutter Demo Home Page** window with a counter button. Close the window when you're done.

## Uninstall Flutter

To remove Flutter from your system, delete the cloned repository and any sample project you created:

```bash
rm -rf ~/flutter
```

Edit `~/.bashrc` and remove the `export PATH="$HOME/flutter/bin:$PATH"` line.

## Next steps

Because you installed Flutter from Git, you can update to newer stable releases at any time by running `flutter upgrade`.

For more information about developing Linux desktop apps with Flutter, see the [Flutter Linux desktop documentation](https://docs.flutter.dev/get-started/install/linux/desktop).
