---
title: Build Arm and multi-architecture images

description: Build an Arm image on a remote Arm builder, build one image for Arm and x86, and verify the architectures it contains.

weight: 3

layout: "learningpathall"
---

## Build an image for Arm

The `depot build` command accepts the same options as `docker buildx build`. Run it from the `hello-arch` directory:

```console
depot build --platform linux/arm64 --load -t hello-arch:arm64 .
```

The `--platform` option selects an Arm builder, whatever the architecture of your computer. By default, the finished image stays in the remote builder's cache. The `--load` option downloads it so that you can run it locally.

If your computer uses Arm, such as a Mac with Apple silicon or an Arm Linux machine, run the image:

```console
docker run --rm hello-arch:arm64
```

The output is:

```output
Hello from arm64
```

{{% notice Note %}}
Running an `arm64` image on an x86 computer needs emulation, even though building it with Depot doesn't. To run the image without emulation, use an Arm system such as an AWS Graviton-based instance.
{{% /notice %}}

## See the layer cache at work

Change the `arm64` message in `hello.c`:

```c
    printf("Hello again from arm64\n");
```

Run the same build command again:

```console
depot build --platform linux/arm64 --load -t hello-arch:arm64 .
```

In the build log, the step that installs `gcc` is marked `CACHED`. Only the steps that depend on `hello.c` run again. The cache belongs to the project, so a teammate or a CI job that builds the same project reuses it too.

## Build one image for Arm and x86

To build for both architectures, list them in the `--platform` option:

```console
depot build --platform linux/arm64,linux/amd64 --save --save-tag v1 .
```

Depot runs the two builds at the same time on separate builders, and joins the results into one multi-architecture image. The `--save` option stores the image in Depot Registry, which is included with your account, and `--save-tag` gives it a name.

{{% notice Note %}}
To push to a different registry, sign in with `docker login`. Then replace the `--save` and `--save-tag` options with `--push` and a full image name, for example `-t <your-registry>/hello-arch:v1`.
{{% /notice %}}

## Verify the architectures in the image

Create a short-lived token, and use it to sign Docker in to Depot Registry:

```console
depot pull-token --project $DEPOT_PROJECT_ID | docker login registry.depot.dev -u x-token --password-stdin
```

Inspect the image without downloading it:

```console
docker buildx imagetools inspect registry.depot.dev/$DEPOT_PROJECT_ID:v1
```

The output includes one entry for `linux/arm64` and one for `linux/amd64`. You might also see entries for `unknown/unknown`. These entries hold build provenance data, not another architecture.

When you pull the image, you can choose an architecture. Download the Arm version:

```console
depot pull --project $DEPOT_PROJECT_ID --platform linux/arm64 -t hello-arch:v1 v1
```

On an Arm computer, run it:

```console
docker run --rm hello-arch:v1
```

The output is:

```output
Hello again from arm64
```

## What you've accomplished and what's next

You've built an Arm image on Arm hardware, built one image for two architectures, and confirmed what the image contains. Next, you'll run the same build automatically with GitHub Actions.
