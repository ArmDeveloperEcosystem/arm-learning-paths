---
title: "Build and inspect the Android application"
description: Build the host tests and Android arm64 runner, then package and inspect the model, shaders and replay assets.
weight: 4
layout: learningpathall
---

## Fetch the image codec headers

After preparing the three-frame temporal capture, build the Android application and inspect it. Start by fetching the image codec headers.

The image codec uses two headers from [stb](https://github.com/nothings/stb). The [download script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/tools/fetch_stb.py) verifies both headers and their license against the [pinned checksums](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/native/third_party/stb/provenance.json).

Fetch the codec headers:

```bash
python3.12 tools/fetch_stb.py
```

Check for three `OK` lines before building.

## Build VGF and the runner

Use the build environment that `prepare.sh` created. Run the following commands from `examples/nss-android`:

```bash
D=artifacts/android
bash scripts/vgf.sh
.cache/nss-dec/venv/bin/python experiments/nss-async/build.py host
.cache/nss-dec/venv/bin/python experiments/nss-async/build.py android
```

Check the host test result:

```bash
grep 'tests passed' "$D/host-test.log"
```

The output is similar to:

```output
100% tests passed, 0 tests failed out of 61
```

The host tests cover binding and submission behavior with simulated resources. A device replay is still required to verify the Vulkan driver and image output.

The [Android build script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/experiments/nss-async/build.py) targets Android arm64-v8a and API 28, with shared libc++. It enables the Vulkan and Vulkan Graph Format (VGF) backends. It disables portable kernels for this fully delegated graph. VGF uses its own FlatBuffers headers. ExecuTorch uses its pinned submodules.

## Package the replay

Run the following script for packaging the replay:

```bash
.cache/nss-dec/venv/bin/python experiments/nss-async/package_main.py
cat "$D/inspection.txt"
(cd "$D" && shasum -a 256 -c SHA256SUMS)
```

The [packaging script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/experiments/nss-async/package_main.py) invokes the inspector, which reads the generated `.pte` file.

The expected output is:

```output
direct_static_vgf=true inputs=1 outputs=2 instructions=1
```

The output also includes a successful checksum for every packaged file. 

The `runtime` directory contains the runner and its shared libraries. The `assets` directory contains your `.pte` file, compiled shaders, and capture. It also contains the sequence description and reference hashes. The script creates `nss-android-arm64.tar.gz` for moving the replay to another host. You can use the directories directly for subsequent steps.

## What you've accomplished and what's next

You've passed the simulated resource and submission tests and built the Android arm64 runner. You've packaged a replay whose model contains one VGF instruction.

Next, you'll run the package on the Android device and verify all three reconstructed frames.
