---
title: "Build and inspect the Android application"
description: Build the host tests and Android arm64 runner, then package and inspect the model, shaders and replay assets.
weight: 4
layout: learningpathall
---

## Fetch the image codec headers

The image codec uses two headers from [stb](https://github.com/nothings/stb). The [download script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/tools/fetch_stb.py) verifies both headers and their license against the [pinned checksums](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/native/third_party/stb/provenance.json).

```bash
python3.12 tools/fetch_stb.py
```

Check for three `OK` lines before building.

## Build VGF and the runner

Use the native build environment that `prepare.sh` created. Run these commands from `examples/nss-android`.

```bash
D=artifacts/android
bash scripts/vgf.sh
.cache/nss-dec/venv/bin/python experiments/nss-async/build.py host
.cache/nss-dec/venv/bin/python experiments/nss-async/build.py android
```

Check the host test result.

```bash
grep 'tests passed' "$D/host-test.log"
```

```output
100% tests passed, 0 tests failed out of 61
```

The host tests cover binding and submission behavior with simulated resources. A device replay is still required to verify the Vulkan driver and image output.

The [native build](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/experiments/nss-async/build.py) targets Android arm64-v8a, API 28, with shared libc++. It enables the Vulkan and VGF backends and disables portable kernels for this fully delegated graph. VGF uses its own FlatBuffers headers. ExecuTorch uses its pinned submodules.

## Package the replay

```bash
.cache/nss-dec/venv/bin/python experiments/nss-async/package_main.py
cat "$D/inspection.txt"
(cd "$D" && shasum -a 256 -c SHA256SUMS)
```

The [packaging script](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/experiments/nss-async/package_main.py) invokes the inspector, which reads the generated PTE. Expect the following line and a successful checksum for every packaged file.

```output
direct_static_vgf=true inputs=1 outputs=2 instructions=1
```

The `runtime` directory contains the runner and its shared libraries. The `assets` directory contains your PTE, compiled shaders, capture, sequence description and reference hashes. The script also creates `nss-android-arm64.tar.gz` for moving the replay to another host. You can use the directories directly in the next step.

## What you've accomplished and what's next

You've passed the simulated resource and submission tests, built the Android arm64 runner and packaged a replay whose model contains one VGF instruction.

Next, you'll run the package on the Android device and verify all three reconstructed frames.
