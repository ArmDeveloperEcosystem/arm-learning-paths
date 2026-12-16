---
title: "Trace a frame through the shared Vulkan device"
weight: 6
layout: learningpathall
---

## Check what the GPU shares

Inspect the combined result you just pulled.

```bash
python3.12 - <<'PY'
import json
with open("first-combined/pipeline.json") as stream:
    report = json.load(stream)
for key in ("shared_device_verified", "boundary_host_copy_bytes_per_frame",
            "temporal_gpu_copy_bytes_per_frame", "allocation_stats"):
    print(key, report[key])
PY
```

Expect a verified device, zero CPU boundary bytes and 2,088,960 bytes copied on the GPU per frame. The allocation counts should show three application bindings and zero VGF-owned boundary allocations.

![Vulkan preprocessing writes one shared input. The VGF graph produces two outputs for reconstruction, which carries temporal history into the next frame.](frame.svg#center "NSS frame processing on one shared Vulkan device")

| Stage | Resource exchange |
|---|---|
| Depth scatter and preprocessing | Vulkan shaders prepare the INT8 input in a buffer the graph can read. |
| NSS inference | VGF reads the input and writes kernel prediction and temporal outputs. |
| Reconstruction | Vulkan shaders read the outputs, produce an HDR frame and update history for the next frame. |

The temporal output still needs a GPU buffer-to-image copy. Startup uploads and output readback also remain. Zero-copy here describes the CPU tensor boundary.

## Locate the upstream and local interfaces

Open `experiments/nss-async/frame_benchmark.cpp`. Find the registration, Method load and identity checks.

```bash
grep -nE 'kCreateOnly|lookup_only|register_external_io|load_method|prepared.context' experiments/nss-async/frame_benchmark.cpp
```

Upstream [ExecuTorch shared-device support](https://github.com/pytorch/executorch/pull/24795) lets the app ask VGF to create a compatible device under a name. The Method looks up that name and the app checks the resulting `VkDevice`. VGF creates the device. The application owns the three boundary allocations. The surrounding Vulkan shaders belong to the application, so the PTE needs only one VGF delegate.

The lab patch adds two independent capabilities.

- **Load-time binding** lets an application provider allocate buffers once VGF knows the tensor requirements. VGF checks the device, memory type, offset alignment and capacity, then keeps the owners alive. This avoids 9,530,880 bytes of duplicate boundary storage in this model.
- **Prepared execution** lets the application submit preprocessing, graph execution and reconstruction together. The queue lock protects submission. Completion waits happen outside that lock. Deferred mode moves the wait later, and the caller must still wait before reusing resources.

The upstream mapped host I/O option alone doesn't provide these shader-to-graph bindings. You can confirm which path ran from the allocation and copy fields above.
