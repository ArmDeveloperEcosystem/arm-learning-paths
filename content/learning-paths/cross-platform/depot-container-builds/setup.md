---
title: Set up Depot and a sample application

description: Install the Depot CLI, create a project, and prepare a small C application that reports the architecture it was compiled for.

weight: 2

layout: "learningpathall"
---

## Choose how to build for Arm

A container image runs on Arm only if it was built for Arm. When your laptop or CI runner uses a different architecture, you need another way to produce the `arm64` image.

There are two common approaches, and each has a cost:

- [Instruction emulation with Docker buildx](/learning-paths/cross-platform/docker/buildx/) works on one machine, but compiling code under emulation is slow
- [Separate machines joined with Docker manifest](/learning-paths/cross-platform/docker/manifest/) avoid emulation, but you maintain a machine for each architecture and run a multi-step process

Depot is a remote container build service that takes a third approach. It starts a BuildKit builder for each architecture you request, so the `arm64` image is built on an Arm CPU and the `amd64` image is built on an x86 CPU. Your computer sends the build context and receives the result. Each project also keeps its layer cache between builds, and everyone who uses the project shares that cache.

You'll use Depot to build a small C application for both architectures.

## Install the Depot CLI

On macOS, install the CLI with Homebrew:

```console
brew install depot/tap/depot
```

On Linux, use the installation script:

```console
curl -L https://depot.dev/install-cli.sh | sh
```

Confirm that the CLI is installed:

```console
depot --version
```

The command prints the installed version.

## Create the sample application

Create a directory for the project:

```console
mkdir hello-arch
cd hello-arch
```

Use a text editor to create a file named `hello.c` with the following code. The compiler sets the architecture macros, so the message shows which architecture the program was compiled for:

```c
#include <stdio.h>

int main(void)
{
#if defined(__aarch64__)
    printf("Hello from arm64\n");
#elif defined(__x86_64__)
    printf("Hello from amd64\n");
#else
    printf("Hello from another architecture\n");
#endif
    return 0;
}
```

Create a file named `Dockerfile` with the following contents. The first stage compiles the program, and the second stage copies only the compiled program into the final image:

```dockerfile
FROM ubuntu:24.04 AS build
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev
WORKDIR /src
COPY hello.c .
RUN gcc -O2 -o hello hello.c

FROM ubuntu:24.04
COPY --from=build /src/hello /usr/local/bin/hello
CMD ["hello"]
```

## Connect the directory to a Depot project

Sign in to your Depot account:

```console
depot login
```

A Depot project holds the layer cache for your builds. Create one for this example:

```console
depot projects create "hello-arch"
```

Link the current directory to the new project, and select `hello-arch` from the list:

```console
depot init
```

The command writes a `depot.json` file that stores the project ID. Display the file:

```console
cat depot.json
```

Copy the value of `id`, and save it in an environment variable. Replace `<your-project-id>` with your value:

```console
export DEPOT_PROJECT_ID=<your-project-id>
```

## What you've accomplished and what's next

You've installed the Depot CLI, created a project, and prepared an application to build. Next, you'll build the application for Arm and then for both architectures.
