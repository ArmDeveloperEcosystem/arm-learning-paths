---
title: Android NDK
description: Install the Android NDK on Arm Linux (aarch64) and verify the Clang cross-compiler for building C and C++ code targeting Android.

draft: true

additional_search_terms:
- android
- ndk
- clang

minutes_to_complete: 10
official_docs: https://developer.android.com/ndk/guides
author: Jason Andrews

weight: 1
tool_install: true
multi_install: false
multitool_install_part: false
layout: installtoolsall
---

The [Android Native Development Kit (NDK)](https://developer.android.com/ndk) is a toolset for compiling C and C++ code into libraries and executables for Android devices. It includes an LLVM-based Clang cross-compiler, linker, root file systems, CMake toolchain files, and the `ndk-build` build script.

Android NDK `r31-beta1` is the first release with Linux `arm64` (`aarch64`) host support. You can install it directly on 64-bit Arm Linux systems, such as cloud-based instances, Arm workstations, or Linux virtual machines running on Windows or macOS. 

{{% notice Note %}}
Linux `arm64` host support in `r31-beta1` is an early beta release. Some host tools, such as `shaderc` and `yasm`, were removed in NDK r31, and you might encounter host-specific issues until the final r31 release.
{{% /notice %}}

## Before you begin

Confirm you're using a 64-bit Arm Linux system by running:

```bash
uname -m
```

The expected output is:

```output
aarch64
```

If you see a different result, you aren't using an Arm computer running 64-bit Linux.

Install `wget` and `unzip` if they aren't already available on your system. On Ubuntu and Debian, run:

```bash
sudo apt update
sudo apt install -y wget unzip
```

On Fedora and Amazon Linux, install the same packages with `dnf`:

```bash
sudo dnf install -y wget unzip
```

## Download and install Android NDK

You install the Android NDK on Arm Linux by downloading the `linux-arm64` zip archive, extracting it, and configuring your environment variables.

{{% notice Note %}}
The following commands use Android NDK version r31-beta1. The same commands work with other versions. Replace the file used in these steps with the file for your version of choice. To find the latest version, see [Android NDK downloads](https://developer.android.com/ndk/downloads) or [Android NDK releases on GitHub](https://github.com/android/ndk/releases).
{{% /notice %}}

Download the Linux `arm64` zip archive:

```bash
wget https://dl.google.com/android/repository/android-ndk-r31-beta1-linux-arm64.zip
```

Extract the archive into your home directory:

```bash
unzip android-ndk-r31-beta1-linux-arm64.zip -d $HOME
```

This command creates the `$HOME/android-ndk-r31-beta1` directory. You can extract the archive to another location, such as `/opt`, and adjust the paths in the next step accordingly.

Set `ANDROID_NDK_HOME` and add the NDK root and prebuilt `linux-arm64` toolchain `bin` directory to your `PATH` in `~/.bashrc`:

```bash
echo 'export ANDROID_NDK_HOME="$HOME/android-ndk-r31-beta1"' >> ~/.bashrc
echo 'export PATH="$ANDROID_NDK_HOME:$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-arm64/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

Build systems such as CMake and Gradle use `ANDROID_NDK_HOME` to locate the NDK. Adding the NDK root and `toolchains/llvm/prebuilt/linux-arm64/bin` to `PATH` makes `ndk-build` and the Android Clang cross-compilers available from any directory.

## Verify the installation

Confirm that the NDK metadata, toolchain binaries, and cross-compiler work as expected.

Inspect `source.properties` to verify the installed NDK revision:

```bash
cat "$ANDROID_NDK_HOME/source.properties"
```

The output is similar to:

```output
Pkg.Desc = Android NDK
Pkg.Revision = 31.0.16996043-beta1
Pkg.BaseRevision = 31.0.16996043
Pkg.ReleaseName = r31-beta1
```

Check the NDK Clang compiler directly from the `linux-arm64` prebuilt directory:

```bash
$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-arm64/bin/clang --version
```

The command prints the Android Clang version string and is similar to (your username may be different):

```output
Android (16836431, based on r614150) clang version 23.0.1 (https://android.googlesource.com/toolchain/llvm-project 52d25c7f6cf8d458a5d1cda9729c2ed757ebe86e)
Target: aarch64-unknown-linux-gnu
Thread model: posix
InstalledDir: /home/ubuntu/android-ndk-r31-beta1/toolchains/llvm/prebuilt/linux-arm64/bin
```

Verify cross-compilation for an Android `arm64-v8a` target by using an editor to create a small C file named `hello.c`:

```c
#include <stdio.h>

int main(void) {
    printf("Hello from Android NDK on Arm Linux\n");
    return 0;
}
```

Compile `hello.c` for Android API level 23 using the target-prefixed Clang wrapper:

```bash
aarch64-linux-android23-clang hello.c -o hello
```

Check the compiled binary format with `file`:

```bash
file hello
```

The output is similar to:

```output
hello: ELF 64-bit LSB pie executable, ARM aarch64, version 1 (SYSV), dynamically linked, interpreter /system/bin/linker64, not stripped
```

## Uninstall Android NDK

To remove the Android NDK, delete the extracted directory and remove the environment variable exports from your shell profile:

```bash
rm -rf "$HOME/android-ndk-r31-beta1"
```

Also edit `~/.bashrc` and remove the `ANDROID_NDK_HOME` and `PATH` lines you added during installation.

You are ready to compile C/C++ project for Android from your Arm Linux host.
