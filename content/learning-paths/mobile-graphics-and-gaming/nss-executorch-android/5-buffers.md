---
title: "Trace a frame through the shared Vulkan device"
description: Inspect the shared Vulkan resources, external tensor bindings and prepared execution path used by one NSS frame.
weight: 6
layout: learningpathall
---

## Check what the GPU shares

After verifying the three reconstructed frames, inspect the shared resources that are used by one frame.

Start by inspecting the combined result that you pulled: 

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

Expect a verified device, zero CPU boundary bytes, and 2,088,960 bytes copied on the GPU per frame. The allocation counts should show three application bindings and zero VGF-owned boundary allocations.

The following diagram and table describe Neural Super Sampling (NSS) frame processing on the shared Vulkan device:

![Vulkan preprocessing writes one shared input. The VGF graph produces two outputs for reconstruction, which carries temporal history into the next frame.#center](frame.svg "NSS frame processing on one shared Vulkan device")

| Stage | Resource exchange |
|---|---|
| Depth scatter and preprocessing | Vulkan shaders prepare the INT8 input in a buffer that the graph can read. |
| NSS inference | Vulkan Graph Format (VGF) reads the input and writes kernel prediction and temporal outputs. |
| Reconstruction | Vulkan shaders read the outputs, produce a high dynamic range (HDR) frame, and update history for the next frame. |

The temporal output still needs a GPU buffer-to-image copy. Startup uploads and output readback also remain. Zero-copy describes the CPU tensor boundary.

## Locate the upstream and local interfaces

Open [the Android runner](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/experiments/nss-async/frame_benchmark.cpp). Find the registration, method load, and identity checks:

```bash
grep -nE 'kCreateOnly|lookup_only|register_external_io|load_method|prepared.context' experiments/nss-async/frame_benchmark.cpp
```

Upstream [ExecuTorch shared-device support](https://github.com/pytorch/executorch/pull/24795) lets the app ask VGF to create a compatible device under a name. The method looks up that name, and the app checks the resulting `VkDevice`. VGF creates the device. The application owns the three boundary allocations. The surrounding Vulkan shaders belong to the application, so the ExecuTorch program needs only one VGF delegate.

The Learning Path patch adds two independent capabilities:

- Load-time binding, which lets an application provider allocate buffers after VGF knows the tensor requirements. VGF checks the device, memory type, offset alignment, and capacity. It then keeps the owners alive. This avoids 9,530,880 bytes of duplicate boundary storage in this model.
- Prepared execution, which lets the application submit preprocessing, graph execution, and reconstruction together. The queue lock protects submission. Completion waits happen outside that lock. Deferred mode moves the wait later. The caller still needs to wait before reusing resources.

In the registered path, the runner passes the same name to the provider registry and the VGF load options:

```cpp
if (allocation_mode == "registered") {
  require(vgf::register_external_io(
              guard.name, vgf_example::nss_registration(registered)) ==
              Error::Ok,
          "Registration failed");
  require(options.set_option(vgf::kExternalIOOption, guard.name) == Error::Ok, "External IO option failed");
}
```

This lets the delegate find the allocation provider of the application when ExecuTorch loads the method.

The upstream mapped host input and output option alone doesn't provide these shader-to-graph bindings. You can confirm which path ran from the allocation and copy fields in `pipeline.json`.

## Follow the resource lifetime in C++

Open [the frame pipeline](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/experiments/nss-async/frame_pipeline.cpp). Check when the application binds the tensors and waits for completion. Inspect [the Vulkan helpers](https://github.com/varunchariArm/arm-nx-lab/blob/273ad710b3835b74136911f3e49901683bb66c9d/examples/nss-android/experiments/nss-async/vulkan.h) for allocation, barriers, and shader commands.

## What you've learned and what's next

You now know which resources cross the shader-to-graph boundaries. You've learned why zero-copy refers specifically to the CPU tensor boundary. You've seen how prepared execution combines the work for one frame into one submission.

Next, you'll measure the latency of the complete preprocessing, inference, and reconstruction pipeline.
