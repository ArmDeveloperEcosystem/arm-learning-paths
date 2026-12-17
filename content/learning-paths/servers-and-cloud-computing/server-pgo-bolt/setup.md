---
title: Prepare your Arm Linux profiling environment
description: Install and verify the LLVM toolchain and Linux Perf, confirm BRBE support, install NGINX build dependencies, and download the source.
weight: 3

layout: learningpathall
---

## Set up tools to build and profile NGINX

Before building NGINX, install and verify the LLVM toolchain and Linux Perf. Then, confirm that Branch Record Buffer Extension (BRBE) branch sampling works on your Arm Linux system. You'll also install the build dependencies and `hey` load generator, and download the NGINX source into a working directory.

## Install and verify the LLVM toolchain and Perf

Confirm that your machine uses the Arm architecture:

```bash
uname -m
```
The expected output is:

```output
aarch64
```

Install the build tools and the packages that you need for downloading the LLVM signing key:

```bash
sudo apt-get update
sudo apt-get install build-essential curl ca-certificates -y
```

Add the [LLVM APT repository](https://apt.llvm.org/) for LLVM 23 on Ubuntu 26.04. The `signed-by` option limits the use of the signing key to this repository:

```bash
sudo install -d -m 0755 /etc/apt/keyrings
curl -fsSL https://apt.llvm.org/llvm-snapshot.gpg.key | sudo tee /etc/apt/keyrings/llvm.asc > /dev/null
echo 'deb [signed-by=/etc/apt/keyrings/llvm.asc] https://apt.llvm.org/resolute/ llvm-toolchain-resolute-23 main' | sudo tee /etc/apt/sources.list.d/llvm-23.list
```

Install Clang, LLD, the LLVM tools, the profiling runtime, and BOLT.

```bash
sudo apt-get update
sudo apt-get install clang-23 lld-23 llvm-23 libclang-rt-23-dev bolt-23 -y
```

Put the LLVM 23 tools first in your `PATH` so that commands such as `clang` and `ld.lld` use this release. Repeat this command if you open a new terminal:

```bash
export PATH="/usr/lib/llvm-23/bin:$PATH"
```

Check the versions of the LLVM tools:

```bash
clang --version
ld.lld --version
llvm-profdata --version
perf2bolt --version
llvm-bolt --version
```

Confirm that Clang, LLD, `llvm-profdata`, `perf2bolt`, and `llvm-bolt` all report LLVM 23.

Next, install Linux Perf. For installation instructions, see the [Linux Perf](/install-guides/perf/) install guide.

Print the version to confirm that Perf is installed:

```bash
perf version
```

## Confirm BRBE support

BRBE is an optional Arm hardware feature that records taken branches in a hardware buffer with minimal runtime overhead. BOLT uses these branch stack samples to reorganize the code layout of the binary.

BRBE requires support from the CPU, the Linux kernel, and the hypervisor if you're using a virtual machine. To test it, record user-space branches with `-j any,u` while `awk` runs a loop:

```bash
perf record -e cycles:u -j any,u -o /tmp/brbe-test.data -- \
    awk 'BEGIN {for (i=0; i<10000000; i++) x+=i; print x}'
```

If `perf` reports that access is limited and `perf_event_paranoid` is `4`, allow user-space profiling:

```bash
sudo sysctl -w kernel.perf_event_paranoid=2
```

This changes permissions for all users until you reboot or restore the original value. 

Check that `perf` recorded branches. The `-F brstack` option shows only branch stacks. The `awk` command skips blank lines, prints the first branch entry, and stops:

```bash
perf script -i /tmp/brbe-test.data -F brstack | awk 'NF {print $1; exit}'
```

The output is similar to:

```output
0xe861b46eb940/0xe861b46edfc8/P/-/-/5/CALL/-
```

The first two addresses show where the branch started and where it went. If you see a pair of addresses, BRBE is working. If the command prints nothing, check that your system supports BRBE before continuing to the BOLT steps.

## Install build dependencies

Install the NGINX build dependencies and the `hey` HTTP load generator:

```bash
sudo apt-get install libpcre2-dev zlib1g-dev hey -y
```

## Set up the working directory

Use a Bash shell as a regular user. Create a working directory, download the NGINX 1.30.5 source, and create the directories that you'll use for future steps:

```bash
cd $HOME && mkdir -p work && cd work
curl -fLO https://nginx.org/download/nginx-1.30.5.tar.gz
mkdir -p nginx out prof/{ir,csir} run/logs
tar -xzf nginx-1.30.5.tar.gz -C nginx --strip-components=1
```

The `out` directory holds each compiled NGINX binary. The `prof/ir` and `prof/csir` directories hold raw profile data from the two compiler instrumentation runs. The `run` directory is the NGINX runtime prefix. NGINX stores its process ID file in `run/logs`.

## What you've accomplished and what's next

You've installed and verified the toolchain, confirmed BRBE support, and downloaded the NGINX source.

Next, you'll configure NGINX with ThinLTO, build the baseline binary, and define the repeatable HTTP workload.
