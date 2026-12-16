---
title: "Build and inspect the Android application"
weight: 4
layout: learningpathall
---

## Build VGF and the runner

Use the native build environment that `prepare.sh` created. Run these commands from the lab root.

```bash
D=artifacts/nss-main-20261216
bash "$D/vgf.sh"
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

The build targets Android arm64-v8a, API 28, with shared libc++. It enables the Vulkan and VGF backends and disables portable kernels for this fully delegated graph. VGF uses its own FlatBuffers headers. ExecuTorch uses its pinned submodules.

## Package the replay

```bash
.cache/nss-dec/venv/bin/python experiments/nss-async/package_main.py
cat "$D/inspection.txt"
(cd "$D" && shasum -a 256 -c SHA256SUMS)
```

The inspector reads the generated PTE. Expect the following line and a successful checksum for every packaged file.

```output
direct_static_vgf=true inputs=1 outputs=2 instructions=1
```

The `runtime` directory contains the runner and its shared libraries. The `assets` directory contains your PTE, compiled shaders, capture, sequence description and reference hashes. The script also creates `nss-android-arm64.tar.gz` for moving the replay to another host. You can use the directories directly in the next step.
