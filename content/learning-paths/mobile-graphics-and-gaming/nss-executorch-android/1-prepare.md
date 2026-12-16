---
title: "Set up the Android and export toolchains"
weight: 2
layout: learningpathall
---

## What will you build?

Build a command-line application that reconstructs a 1920 × 1080 high dynamic range (HDR) frame from a 960 × 540 render. Neural Super Sampling (NSS) uses previous frames, so you'll replay a history reset followed by two frames that reuse earlier results.

You'll compile the INT8 neural network ahead of time (AoT), run it between Vulkan shaders and check that combining three submissions into one preserves all three output images. The application uses Android Debug Bridge (ADB) and needs no APK or display.

## Check the hardware

Use a Mac with Apple silicon, macOS 14 or later, and an arm64 Android device with a compatible Arm Mali GPU. The driver must expose Vulkan 1.3, `VK_ARM_data_graph`, `VK_ARM_tensors`, a queue that supports graphics, compute and data graphs, and the shader features used by NSS, including custom border colors. Android version alone doesn't establish support. You can complete the export, build and host tests without the device.

Install Xcode Command Line Tools, Git, Python 3.12, [CMake](https://learn.arm.com/install-guides/cmake/) 3.24 or later, Ninja, Shaderc (`glslc`), FlatBuffers (`flatc`), [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) and [Android NDK](https://learn.arm.com/install-guides/android-ndk/) 30.0.15729638. Use the standard macOS SDK directory. Check the tools before downloading the model.

```bash
xcode-select -p
command -v git python3.12 cmake ninja glslc flatc adb
test -f "$HOME/Library/Android/sdk/ndk/30.0.15729638/build/cmake/android.toolchain.cmake" && echo "NDK found"
```

Check for seven executable paths and `NDK found`.

## Create the project from the lessons

The project files appear in expandable sections at the end of each lesson. You can inspect individual files there. To create all of them at once, check out just this Learning Path and extract its labeled code blocks. Use a new directory and keep the same terminal open.

```bash
mkdir "$HOME/nss-lab"
cd "$HOME/nss-lab"
git clone --depth 1 --filter=blob:none --sparse https://github.com/ArmDeveloperEcosystem/arm-learning-paths.git lessons
LP=content/learning-paths/mobile-graphics-and-gaming/nss-executorch-android
git -C lessons sparse-checkout set "$LP"
git -C lessons rev-parse HEAD
```

Record the commit so you can repeat the exercise with the same source. The following command reads the six numbered Markdown files and writes the project into your current directory. It refuses to overwrite existing files.

```bash
python3.12 - "lessons/$LP" <<'PY'
from pathlib import Path
import re
import sys

pages = sorted(Path(sys.argv[1]).glob("[1-6]-*.md"))
files = {}
pattern = r"<summary><code>([^<]+)</code></summary>\s+\x60{3}\w+\n(.*?)^\x60{3}$"
for page in pages:
    for name, source in re.findall(pattern, page.read_text(), re.M | re.S):
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or path in files:
            raise ValueError(name)
        files[path] = source
if len(pages) != 6 or len(files) != 37:
    raise SystemExit("Check the Learning Path directory and revision")
for path, source in files.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        stream.write(source)
print(f"Created {len(files)} files")
PY
```

Expect `Created 37 files`. Review `prepare.sh` and the patch below before running the setup script. The original lab code uses Apache-2.0. The patch modifies BSD-licensed ExecuTorch code. See the included license files for the terms of each dependency.

```bash
cat prepare.sh
bash prepare.sh
```

The script fetches the pinned runtime, its submodules, VGF 0.11.0 and FlatBuffers 25.2.10. It applies the local patch once and generates Python bindings for the VGF schema. Check the source revision and patch.

```bash
ET=.cache/nss-dec/src/executorch
D=artifacts/nss-main-20261216
git -C "$ET" rev-parse HEAD
git -C "$ET" apply --reverse --check "$PWD/$D/nss-shared-io.patch"
```

Expect `7deb8293656234110e9a499ffcf370016e00452e` and a silent reverse check. The check leaves the patch in place.

## Isolate the Python exporter

The exporter uses the released ExecuTorch 1.6.0 Python package, PyTorch 2.15.0 and Arm Model Converter 0.11.0. The Android runtime uses the newer pinned source revision for shared-device support. Keeping the environments separate prevents the exporter from changing the runtime build tools.

```bash
python3.12 -m venv .aot
.aot/bin/python -m pip install -r requirements-aot.txt
.aot/bin/python -m pip install --target .cache/nss-python -r models/requirements-nss-host.txt
.aot/bin/python -c 'from importlib.metadata import version; print(version("executorch"))'
```

Expect `1.6.0`. Use the explicit Python paths in each step and keep Python assertions enabled for the export checks.

## Review the setup and runtime patch

Start with `prepare.sh` to see the pinned revisions. In the patch, search for `VGFExternalIO` to inspect buffer ownership and `VGFPreparedExecution` to follow submission and completion. The first setup command extracts the files from all six lessons.

<details>
<summary><code>artifacts/nss-main-20261216/submodules.txt</code></summary>

```text
 8864cdc896bbc2a9b6eb36b3218fc9ef57908d77 backends/vulkan/third-party/Vulkan-Headers (8864cdc)
 a6bfc237255a6bac1513f7c1ebde6d8aed6b5191 backends/vulkan/third-party/VulkanMemoryAllocator (a6bfc23)
 49ba6858c13516019d699d94c31d5814025dd005 backends/vulkan/third-party/volk (49ba685)
 b408327ac2a15ec3e43352421954f5b1967701d1 backends/xnnpack/third-party/FXdiv (b408327)
 783a616b2197d7e48d6507210d1d0009fbf1f590 backends/xnnpack/third-party/cpuinfo (783a616)
 a56dcd79c699366e7ac6466792c3025883ff7704 backends/xnnpack/third-party/pthreadpool (a56dcd7)
 595bf0007ab1929570c7671f091313c8fc20644e third-party/flatbuffers (595bf00)
 896db54787e8b730a6be482c69324751f3f5f117 third-party/flatcc (896db54)
 a738fdf9338412f83ab3f26f31ac11ed3f3ec4bd third-party/gflags (a738fdf)
 e2239ee6043f73722e7aa812a459f54a28552929 third-party/googletest (e2239ee)
 ac0133ea89a8fd730a9cc9649c5226a9995dc3e1 third-party/json (ac0133e)
```

</details>

<details>
<summary><code>models/requirements-nss-host.txt</code></summary>

```text
annotated-types==0.8.0
click==8.3.1
markdown-it-py==4.2.0
mdurl==0.1.2
pydantic==2.12.5
pydantic_core==2.41.5
Pygments==2.21.0
rich==13.9.3
typing_extensions==4.16.0
typing-inspection==0.4.4
```

</details>

<details>
<summary><code>prepare.sh</code></summary>

```bash
set -eu
D=artifacts/nss-main-20261216
ET=.cache/nss-dec/src/executorch
mkdir -p .cache/nss-dec/src .cache/src
python3.12 -m venv .cache/nss-dec/venv
. .cache/nss-dec/venv/bin/activate
python -m pip install PyYAML==6.0.3 packaging==25.0
git init "$ET"
git -C "$ET" remote add origin https://github.com/pytorch/executorch.git
git -C "$ET" fetch --depth 1 origin 7deb8293656234110e9a499ffcf370016e00452e
git -C "$ET" checkout --detach FETCH_HEAD
git -C "$ET" submodule update --init --depth 1 --jobs 8 backends/vulkan/third-party/Vulkan-Headers backends/vulkan/third-party/VulkanMemoryAllocator backends/vulkan/third-party/volk backends/xnnpack/third-party/FXdiv backends/xnnpack/third-party/cpuinfo backends/xnnpack/third-party/pthreadpool third-party/flatbuffers third-party/flatcc third-party/gflags third-party/googletest third-party/json
git -C "$ET" apply --check "$PWD/$D/nss-shared-io.patch"
git -C "$ET" apply "$PWD/$D/nss-shared-io.patch"
git clone https://github.com/arm/ai-ml-sdk-vgf-library.git .cache/src/vgf-lib-0.11.0
git -C .cache/src/vgf-lib-0.11.0 checkout c808f27f82bc4d299ef50b3cb7a36f7d16672694
git clone https://github.com/google/flatbuffers.git .cache/src/vgf-flatbuffers
git -C .cache/src/vgf-flatbuffers checkout 1c514626e83c20fffa8557e75641848e1e15cd5e
mkdir -p .cache/nss-vgf-schema
flatc --python -o .cache/nss-vgf-schema .cache/src/vgf-lib-0.11.0/schema/vgf.fbs
```

</details>

<details>
<summary><code>requirements-aot.txt</code></summary>

```text
ai_ml_emulation_layer_for_vulkan==0.11.0
ai_ml_sdk_model_converter==0.11.0
antlr4-python3-runtime==4.9.3
anyio==4.16.0
attrs==26.1.0
cattrs==26.2.1
certifi==2026.10.23
charset-normalizer==3.5.2
click==8.5.1
cloudpickle==3.1.2
coremltools==9.0
executorch==1.6.0
filelock==4.2.10
flatbuffers==25.2.10
fsspec==2026.9.0
h11==0.16.0
hf-xet==1.8.0
httpcore2==2.16.0
httpx2==2.16.0
huggingface_hub==2.4.0
hydra-core==1.3.8
idna==3.20
Jinja2==3.1.6
joblib==1.6.0
jsonschema==4.24.0
jsonschema-specifications==2025.9.1
MarkupSafe==3.0.4
ml_dtypes==0.5.1
mpmath==1.3.0
narwhals==2.28.0
networkx==3.7
numpy==2.1.3
omegaconf==2.3.1
packaging==26.3
pandas==3.1.1
pillow==13.0.0
protobuf==7.36.2
py-cpuinfo==9.0.0
pyaml==26.7.0
python-dateutil==4.0.0
pytorch_tokenizers==1.6.0
PyYAML==6.0.3
referencing==0.37.0
regex==2026.11.9
requests==2.34.2
rpds-py==2026.9.1
ruamel.yaml==0.19.1
safetensors==0.8.0
scikit-learn==1.9.1
scipy==1.18.1
semver==3.0.4
sentencepiece==0.2.3
setuptools==84.2.1
sympy==1.14.0
tabulate==0.10.0
threadpoolctl==3.8.0
tiktoken==0.14.0
tokenizers==0.23.3
torch==2.15.0
torchao==0.18.0
torchvision==0.29.2
tosa-tools==2026.5.0
tqdm==4.70.1
truststore==0.10.5
typing_extensions==4.16.0
tzdata==2026.6
urllib3==2.8.0
```

</details>

<details>
<summary><code>artifacts/nss-main-20261216/nss-shared-io.patch</code></summary>

```diff
diff --git a/backends/arm/CMakeLists.txt b/backends/arm/CMakeLists.txt
index 13224da..5ca1289 100644
--- a/backends/arm/CMakeLists.txt
+++ b/backends/arm/CMakeLists.txt
@@ -307,6 +307,8 @@ if(EXECUTORCH_BUILD_VGF)
       backends/arm/runtime/VGFSetup.cpp
       backends/arm/runtime/VGFSharedDevice.cpp
       backends/arm/runtime/VGFZeroCopy.cpp
+      backends/arm/runtime/VGFPreparedExecution.cpp
+      backends/arm/runtime/VGFExternalIO.cpp
       backends/arm/runtime/VGFNeuralStatistics.cpp
       backends/arm/runtime/VGFValidation.cpp
   )
diff --git a/backends/arm/runtime/VGFBackend.cpp b/backends/arm/runtime/VGFBackend.cpp
index a071dc0..5fd1c66 100644
--- a/backends/arm/runtime/VGFBackend.cpp
+++ b/backends/arm/runtime/VGFBackend.cpp
@@ -68,12 +68,16 @@ using executorch::runtime::EventTracerEntry;

 #include <executorch/backends/arm/runtime/VGFBoundaryIO.h>
 #include <executorch/backends/arm/runtime/VGFExecutionStats.h>
+#include <executorch/backends/arm/runtime/VGFExternalIO.h>
+#include <executorch/backends/arm/runtime/VGFPreparedExecutionInternal.h>
+#include <executorch/backends/arm/runtime/VGFResourceBindingInternal.h>
 #include <executorch/backends/arm/runtime/VGFSetup.h>
 #include <executorch/backends/arm/runtime/VGFSharedDevice.h>
 #if defined(EXECUTORCH_VGF_SHARED_DEVICE) && EXECUTORCH_VGF_SHARED_DEVICE
 #include <executorch/backends/vulkan/runtime/vk_api/Runtime.h>
 #include <exception>
 #endif
+#include <executorch/runtime/executor/method.h>

 namespace executorch {
 namespace backends {
@@ -448,6 +452,436 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
  public:
   VGFBackend() = default;

+  class PreparedDriver final : public detail::PreparedDriver {
+   public:
+    PreparedDriver(const VGFBackend* backend, VgfRepr* repr)
+        : backend_(backend), repr_(repr), context_(repr->prepared_context()) {}
+    ~PreparedDriver() override {
+      drain();
+      {
+        const std::lock_guard<std::mutex> lock(backend_->mutex_);
+        if (!imports_.empty()) {
+          // Remove command buffers/descriptors before imported tensor views.
+          // free_vgf is idempotent; Method destruction follows driver teardown.
+          repr_->invalidate_execution_state();
+          repr_->free_vgf();
+          for (auto& item : imports_) item->destroy_gpu();
+        }
+        if (auxiliary_fence_) vkDestroyFence(context_.device, auxiliary_fence_, nullptr);
+        for (auto& view : views_) vkDestroyBuffer(context_.device, view.second.buffer, nullptr);
+        for (auto& entry : const_cast<VGFBackend*>(backend_)->mapped_boundary_reprs_)
+          if (entry.repr == repr_ && entry.prepared_owner == this) entry.prepared_owner = nullptr;
+      }
+      // Owners may release independent device leases; never do that while
+      // holding the backend mutex used by the device-lease deleter.
+      imports_.clear();
+    }
+    VgfFusedDeviceContext context() const noexcept override {
+      return context_;
+    }
+    VkInstance instance() const noexcept override {
+      return repr_->prepared_instance();
+    }
+    bool has_external_bindings() const override {
+      return bool(repr_->load_registration);
+    }
+    VgfAllocationStats allocation_stats() const override {
+      return {
+          repr_->owned_boundary_allocations,
+          repr_->owned_boundary_bytes,
+          imports_.size() + repr_->load_allocations.size()};
+    }
+    std::shared_ptr<void> retain_device() const override {
+      auto* backend = const_cast<VGFBackend*>(backend_);
+      const std::lock_guard<std::mutex> lock(backend->mutex_);
+      return repr_->uses_shared_device() ? repr_->shared_device_owner() : backend->retain_device_locked();
+    }
+    Result<VgfExternalIORequirements> describe_external_io(bool input, size_t index) override {
+      const std::lock_guard<std::mutex> lock(backend_->mutex_);
+      auto d = describe_io_locked(input, index);
+      if (!d.ok()) return d.error();
+      const auto io_index = (input ? repr_->model_input_io_index : repr_->model_output_io_index)[index];
+      if (size_t(io_index) >= repr_->zero_copy_io_metadata.size() ||
+          !repr_->zero_copy_io_metadata[io_index].eligible)
+        return Error::NotSupported;
+      VkMemoryDedicatedRequirements dedicated{VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
+      VkMemoryRequirements2 requirements{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &dedicated};
+      VkTensorMemoryRequirementsInfoARM info{VK_STRUCTURE_TYPE_TENSOR_MEMORY_REQUIREMENTS_INFO_ARM};
+      info.tensor = repr_->IOs[io_index].tensor;
+      vkGetTensorMemoryRequirementsARM(context_.device, &info, &requirements);
+      if (dedicated.requiresDedicatedAllocation) return Error::NotSupported;
+      return VgfExternalIORequirements{std::move(d.get()), requirements.memoryRequirements};
+    }
+    Error bind_external_io(const VgfExternalIOBindingSetRequest& request) override {
+      const std::lock_guard<std::mutex> lock(backend_->mutex_);
+      if (!imports_.empty() || !views_.empty()) return Error::InvalidState;
+      if (request.bindings.size() != repr_->model_input_count + repr_->model_output_count)
+        return Error::InvalidArgument;
+      VkPhysicalDeviceMemoryProperties properties;
+      vkGetPhysicalDeviceMemoryProperties(context_.physical_device, &properties);
+      std::vector<std::shared_ptr<ImportedTensor>> candidates;
+      for (const auto& binding : request.bindings) {
+        const bool input = binding.binding.slot == SlotType::Input;
+        const auto index = binding.binding.index;
+        const auto io_index = (input ? repr_->model_input_io_index : repr_->model_output_io_index)[index];
+        if (io_index < 0 || size_t(io_index) >= repr_->zero_copy_io_metadata.size())
+          return Error::NotSupported;
+        const auto& m = repr_->zero_copy_io_metadata[io_index];
+        if (!m.eligible || m.tensor_create_flags || m.tiling != VK_TENSOR_TILING_LINEAR_ARM ||
+            m.has_alias_group || m.has_incompatible_image_aliasing || m.bindings.empty())
+          return Error::NotSupported;
+        auto item = std::make_shared<ImportedTensor>();
+        item->device = context_.device; item->io_index = io_index;
+        item->allocation = binding.allocation;
+        VkTensorDescriptionARM description{VK_STRUCTURE_TYPE_TENSOR_DESCRIPTION_ARM};
+        description.tiling = m.tiling; description.format = m.format;
+        description.dimensionCount = static_cast<uint32_t>(m.dimensions.size());
+        description.pDimensions = m.dimensions.data();
+        description.pStrides = m.has_explicit_strides ? m.strides.data() : nullptr;
+        description.usage = m.usage;
+        VkTensorCreateInfoARM create{VK_STRUCTURE_TYPE_TENSOR_CREATE_INFO_ARM};
+        create.pDescription = &description; create.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
+        if (vkCreateTensorARM(context_.device, &create, nullptr, &item->tensor) != VK_SUCCESS)
+          return Error::Internal;
+        VkMemoryDedicatedRequirements td{VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
+        VkMemoryRequirements2 tr{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &td};
+        VkTensorMemoryRequirementsInfoARM ti{VK_STRUCTURE_TYPE_TENSOR_MEMORY_REQUIREMENTS_INFO_ARM};
+        ti.tensor = item->tensor;
+        vkGetTensorMemoryRequirementsARM(context_.device, &ti, &tr);
+        VkMemoryDedicatedRequirements bd{VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
+        VkMemoryRequirements2 br{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &bd};
+        VkBufferMemoryRequirementsInfo2 bi{VK_STRUCTURE_TYPE_BUFFER_MEMORY_REQUIREMENTS_INFO_2};
+        bi.buffer = item->allocation.buffer;
+        vkGetBufferMemoryRequirements2(context_.device, &bi, &br);
+        auto status = detail::validate_application_memory(item->allocation, tr.memoryRequirements,
+            br.memoryRequirements, properties, td.requiresDedicatedAllocation || bd.requiresDedicatedAllocation);
+        if (status != Error::Ok) return status;
+        VkBindTensorMemoryInfoARM bind{VK_STRUCTURE_TYPE_BIND_TENSOR_MEMORY_INFO_ARM};
+        bind.tensor = item->tensor; bind.memory = item->allocation.memory;
+        bind.memoryOffset = item->allocation.memory_offset;
+        if (vkBindTensorMemoryARM(context_.device, 1, &bind) != VK_SUCCESS) return Error::Internal;
+        VkTensorViewCreateInfoARM view{VK_STRUCTURE_TYPE_TENSOR_VIEW_CREATE_INFO_ARM};
+        view.tensor = item->tensor; view.format = m.format;
+        if (vkCreateTensorViewARM(context_.device, &view, nullptr, &item->tensor_view) != VK_SUCCESS)
+          return Error::Internal;
+        item->view.buffer = item->allocation.buffer; item->view.memory = item->allocation.memory;
+        item->view.memory_offset = item->allocation.memory_offset;
+        item->view.memory_allocation_bytes = item->allocation.allocation_bytes;
+        item->view.memory_type_index = item->allocation.memory_type_index;
+        item->view.coherent = bool(properties.memoryTypes[item->allocation.memory_type_index].propertyFlags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
+        item->view.mapped = item->allocation.mapped_base ?
+            static_cast<uint8_t*>(item->allocation.mapped_base) + item->allocation.memory_offset : nullptr;
+        item->view.bytes = binding.binding.expected.bytes;
+        item->view.shape = binding.binding.expected.shape;
+        item->view.format = binding.binding.expected.format;
+        item->view.usage = item->allocation.usage;
+        candidates.push_back(std::move(item));
+      }
+      // Keep every imported object if publication fails: descriptors may already
+      // refer to it. The prepared state becomes terminal and teardown owns cleanup.
+      imports_ = std::move(candidates);
+      for (const auto& item : imports_)
+        if (!repr_->activate_prepared_external_view(item->io_index, item->tensor_view)) {
+          repr_->invalidate_execution_state(); return Error::Internal;
+        }
+      if (!repr_->flush_boundary_bindings()) {
+        repr_->invalidate_execution_state(); return Error::Internal;
+      }
+      return Error::Ok;
+    }
+    Result<VgfIORequirements> describe_io(bool input, size_t index) override {
+      const std::lock_guard<std::mutex> lock(backend_->mutex_);
+      return describe_io_locked(input, index);
+    }
+    Result<VgfIORequirements> describe_io_locked(bool input, size_t index) {
+      const auto& indices =
+          input ? repr_->model_input_io_index : repr_->model_output_io_index;
+      if (index >=
+          (input ? repr_->model_input_count : repr_->model_output_count))
+        return Error::InvalidArgument;
+      const auto io_index = indices[index];
+      if (io_index < 0 || size_t(io_index) >= repr_->IOs.size())
+        return Error::NotSupported;
+      const auto& io = repr_->IOs[io_index];
+      if ((!io.owned_mapped_boundary_eligible && !repr_->load_registration) ||
+          !io.memory_properties_known ||
+          (!io.owns_memory && !repr_->load_registration) ||
+          !io.persistent_memory || io.memory_type_index >= 32 ||
+          io.descriptor_type != VK_DESCRIPTOR_TYPE_TENSOR_ARM ||
+          io.elt_size != 1 || io.tensor_format == VK_FORMAT_UNDEFINED)
+        return Error::NotSupported;
+      size_t dense = 1;
+      for (size_t d = io.size.size(); d-- > 0;) {
+        if (io.size[d] <= 0 ||
+            (!io.stride.empty() &&
+             (io.stride.size() != io.size.size() ||
+              io.stride[d] != int64_t(dense))))
+          return Error::NotSupported;
+        if (size_t(io.size[d]) > SIZE_MAX / dense)
+          return Error::NotSupported;
+        dense *= size_t(io.size[d]);
+      }
+      if (dense != io.allocation_size || io.size.empty())
+        return Error::NotSupported;
+      VgfIORequirements description;
+      description.shape = io.size;
+      description.format = io.tensor_format;
+      description.bytes = io.allocation_size;
+      description.usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
+          VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT;
+      return description;
+    }
+    Result<VgfGpuBufferView> gpu_buffer(bool input, size_t index) override {
+      const std::lock_guard<std::mutex> lock(backend_->mutex_);
+      auto description = describe_io_locked(input, index);
+      if (!description.ok())
+        return description.error();
+      const auto io_index =
+          (input ? repr_->model_input_io_index
+                 : repr_->model_output_io_index)[index];
+      for (const auto& loaded : repr_->load_allocations) {
+        if (loaded.first != size_t(io_index))
+          continue;
+        const auto& a = loaded.second;
+        VgfGpuBufferView view;
+        view.buffer = a.buffer;
+        view.memory = a.memory;
+        view.memory_offset = a.memory_offset;
+        view.mapped = static_cast<uint8_t*>(a.mapped_base) + a.memory_offset;
+        view.bytes = description->bytes;
+        view.memory_allocation_bytes = a.allocation_bytes;
+        view.memory_type_index = a.memory_type_index;
+        view.coherent = bool(
+            repr_->IOs[io_index].memory_property_flags &
+            VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
+        view.shape = description->shape;
+        view.format = description->format;
+        view.usage = a.usage;
+        return view;
+      }
+      for (const auto& item : imports_)
+        if (item->io_index == size_t(io_index)) return item->view;
+      for (const auto& cached : views_)
+        if (cached.first == size_t(io_index))
+          return cached.second;
+      const auto& io = repr_->IOs[io_index];
+      VkMemoryDedicatedRequirements td{
+          VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
+      VkMemoryRequirements2 tr{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &td};
+      VkTensorMemoryRequirementsInfoARM ti{
+          VK_STRUCTURE_TYPE_TENSOR_MEMORY_REQUIREMENTS_INFO_ARM};
+      ti.tensor = io.tensor;
+      vkGetTensorMemoryRequirementsARM(context_.device, &ti, &tr);
+      if (td.requiresDedicatedAllocation)
+        return Error::NotSupported;
+      VgfGpuBufferView view;
+      VkBufferCreateInfo info{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
+      info.size = io.allocation_size;
+      info.usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
+          VK_BUFFER_USAGE_TRANSFER_SRC_BIT | VK_BUFFER_USAGE_TRANSFER_DST_BIT;
+      info.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
+      if (vkCreateBuffer(context_.device, &info, nullptr, &view.buffer) !=
+          VK_SUCCESS)
+        return Error::Internal;
+      VkMemoryDedicatedRequirements bd{
+          VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
+      VkMemoryRequirements2 br{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &bd};
+      VkBufferMemoryRequirementsInfo2 bi{
+          VK_STRUCTURE_TYPE_BUFFER_MEMORY_REQUIREMENTS_INFO_2};
+      bi.buffer = view.buffer;
+      vkGetBufferMemoryRequirements2(context_.device, &bi, &br);
+      const auto bit = 1u << io.memory_type_index;
+      if (bd.requiresDedicatedAllocation ||
+          !(br.memoryRequirements.memoryTypeBits & bit) ||
+          !(tr.memoryRequirements.memoryTypeBits & bit) ||
+          br.memoryRequirements.size > io.memory_allocation_size ||
+          tr.memoryRequirements.size > io.memory_allocation_size) {
+        vkDestroyBuffer(context_.device, view.buffer, nullptr);
+        return Error::NotSupported;
+      }
+      if (vkBindBufferMemory(context_.device, view.buffer, io.memory, 0) !=
+          VK_SUCCESS) {
+        vkDestroyBuffer(context_.device, view.buffer, nullptr);
+        return Error::Internal;
+      }
+      view.memory = io.memory;
+      view.mapped = io.persistent_memory;
+      view.bytes = io.allocation_size;
+      view.memory_allocation_bytes = io.memory_allocation_size;
+      view.memory_type_index = io.memory_type_index;
+      view.coherent =
+          bool(io.memory_property_flags & VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
+      view.shape.assign(io.size.begin(), io.size.end());
+      view.format = description->format;
+      view.usage = info.usage;
+      views_.emplace_back(size_t(io_index), view);
+      return view;
+    }
+    Error execute_commands(VkCommandBuffer command) override {
+      if (!auxiliary_fence_) {
+        VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
+        if (vkCreateFence(context_.device, &fi, nullptr, &auxiliary_fence_) != VK_SUCCESS) return Error::Internal;
+      } else if (vkResetFences(context_.device, 1, &auxiliary_fence_) != VK_SUCCESS) return Error::Internal;
+      const auto fence = auxiliary_fence_;
+      VkSubmitInfo info{VK_STRUCTURE_TYPE_SUBMIT_INFO};
+      info.commandBufferCount = 1;
+      info.pCommandBuffers = &command;
+      VkResult result;
+      {
+        const std::lock_guard<std::mutex> lock(backend_->mutex_);
+        result = repr_->submit_to_queue(&info, fence);
+      }
+      if (result == VK_SUCCESS)
+        result =
+            vkWaitForFences(context_.device, 1, &fence, VK_TRUE, UINT64_MAX);
+      if (result != VK_SUCCESS) {
+        const std::lock_guard<std::mutex> lock(backend_->mutex_);
+        const auto idle = repr_->drain_prepared_error();
+        ET_CHECK_MSG(
+            idle == VK_SUCCESS || idle == VK_ERROR_DEVICE_LOST,
+            "Cannot retire auxiliary command resources without quiescence");
+        repr_->invalidate_execution_state();
+      }
+      return result == VK_SUCCESS ? Error::Ok : Error::Internal;
+    }
+    VkResult submit(const VgfPreparedSubmit& request) noexcept override {
+      const std::lock_guard<std::mutex> lock(backend_->mutex_);
+      needs_drain_ = true;
+      return repr_->enqueue_prepared(request);
+    }
+    VkResult poll() noexcept override {
+      const auto result = repr_->poll_prepared();
+      if (result == VK_SUCCESS)
+        needs_drain_ = false;
+      return result;
+    }
+    VkResult wait(uint64_t timeout_ns) noexcept override {
+      // The owning prepared state pins the Method. No queue/pool mutex is held
+      // across the fence wait, so independent delegate submissions can proceed.
+      const auto result = repr_->wait_prepared(timeout_ns);
+      if (result == VK_SUCCESS)
+        needs_drain_ = false;
+      return result;
+    }
+    void drain() noexcept override {
+      if (!needs_drain_)
+        return;
+      const auto result =
+          repr_->wait_prepared(std::numeric_limits<uint64_t>::max());
+      if (result != VK_SUCCESS) {
+        // Error recovery only. Ordinary completion waits on this graph's fence
+        // without holding the shared queue/pool mutex.
+        const std::lock_guard<std::mutex> lock(backend_->mutex_);
+        if (repr_->drain_prepared_error() == VK_ERROR_DEVICE_LOST) {
+          repr_->invalidate_execution_state();
+        } else {
+          repr_->reset_prepared_after_idle();
+        }
+      }
+      needs_drain_ = false;
+    }
+    Error transfer(bool input, size_t index, void* data, size_t bytes) noexcept
+        override {
+      const std::lock_guard<std::mutex> lock(backend_->mutex_);
+      if (!repr_->is_execution_valid())
+        return Error::InvalidState;
+      VgfMappedBoundaryBuffer mapping;
+      auto result =
+          repr_->get_owned_mapped_boundary_buffer(input, index, &mapping);
+      if (result != Error::Ok)
+        return result;
+      if (mapping.logical_nbytes != bytes)
+        return Error::InvalidArgument;
+      const auto io = input ? repr_->model_input_io_index[index]
+                            : repr_->model_output_io_index[index];
+      if (input) {
+        std::memcpy(mapping.data, data, bytes);
+        return repr_->flush_io_host_writes(io) ? Error::Ok : Error::Internal;
+      }
+      if (!repr_->invalidate_io_host_reads(io))
+        return Error::Internal;
+      std::memcpy(data, mapping.data, bytes);
+      return Error::Ok;
+    }
+
+   private:
+    struct ImportedTensor {
+      VkDevice device = VK_NULL_HANDLE;
+      size_t io_index = 0;
+      VgfApplicationAllocation allocation;
+      VkTensorARM tensor = VK_NULL_HANDLE;
+      VkTensorViewARM tensor_view = VK_NULL_HANDLE;
+      VgfGpuBufferView view;
+      void destroy_gpu() {
+        if (tensor_view) vkDestroyTensorViewARM(device, tensor_view, nullptr);
+        if (tensor) vkDestroyTensorARM(device, tensor, nullptr);
+        tensor_view = VK_NULL_HANDLE; tensor = VK_NULL_HANDLE;
+      }
+      ~ImportedTensor() { destroy_gpu(); }
+    };
+    std::vector<std::shared_ptr<ImportedTensor>> imports_;
+    const VGFBackend* backend_;
+    VgfRepr* repr_;
+    VgfFusedDeviceContext context_;
+    bool needs_drain_ = false;
+    VkFence auxiliary_fence_ = VK_NULL_HANDLE;
+    std::vector<std::pair<size_t, VgfGpuBufferView>> views_;
+  };
+
+  Result<std::unique_ptr<detail::PreparedDriver>> acquire_prepared(
+      const executorch::runtime::Method& method) const {
+    const auto meta = method.method_meta();
+    if (!meta.is_direct_static_delegate("VgfBackend"))
+      return Error::NotSupported;
+    const std::lock_guard<std::mutex> lock(mutex_);
+    MappedBoundaryEntry* match = nullptr;
+    for (auto& entry : const_cast<VGFBackend*>(this)->mapped_boundary_reprs_) {
+      if (entry.method_allocator != method.method_allocator())
+        continue;
+      if (match)
+        return Error::NotSupported;
+      match = &entry;
+    }
+    if (!match)
+      return Error::NotFound;
+    if (match->prepared_owner || !match->repr->is_execution_valid())
+      return Error::InvalidState;
+    if (meta.num_inputs() != match->repr->model_input_count ||
+        meta.num_outputs() != match->repr->model_output_count)
+      return Error::NotSupported;
+    for (bool input : {true, false}) {
+      const auto count = input ? meta.num_inputs() : meta.num_outputs();
+      for (size_t index = 0; index < count; ++index) {
+        const auto info = input ? meta.input_tensor_meta(index)
+                                : meta.output_tensor_meta(index);
+        if (!info.ok())
+          return Error::NotSupported;
+        if (match->repr->load_registration) {
+          const auto io = input ? match->repr->model_input_io_index[index]
+                                : match->repr->model_output_io_index[index];
+          if (io < 0 || size_t(io) >= match->repr->IOs.size() ||
+              match->repr->IOs[io].allocation_size != info->nbytes())
+            return Error::NotSupported;
+          continue;
+        }
+        VgfMappedBoundaryBuffer mapping;
+        const auto status = match->repr->get_owned_mapped_boundary_buffer(
+            input, index, &mapping);
+        if (status != Error::Ok)
+          return status;
+        if (mapping.logical_nbytes != info->nbytes())
+          return Error::NotSupported;
+        const auto io = input ? match->repr->model_input_io_index[index]
+                              : match->repr->model_output_io_index[index];
+        if (match->repr->is_import_active(io))
+          return Error::InvalidState;
+      }
+    }
+    auto driver = std::make_unique<PreparedDriver>(this, match->repr);
+    match->prepared_owner = driver.get();
+    return std::unique_ptr<detail::PreparedDriver>(std::move(driver));
+  }
+
   Error get_mapped_boundary_buffer(
       const executorch::runtime::MemoryAllocator* method_allocator,
       bool input,
@@ -481,7 +915,7 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
     if (match == nullptr) {
       return Error::NotFound;
     }
-    if (!match->repr->is_execution_valid()) {
+    if (match->prepared_owner || !match->repr->is_execution_valid()) {
       return Error::InvalidState;
     }
     const Error status = match->repr->get_owned_mapped_boundary_buffer(
@@ -591,9 +1025,20 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
       BackendInitContext& context,
       FreeableBuffer* processed,
       ArrayRef<CompileSpec> compile_specs) const override {
+    std::vector<std::shared_ptr<void>> deferred_owners;
+    std::shared_ptr<const VgfExternalIORegistration> deferred_registration;
+    std::shared_ptr<void> init_device_owner;
     auto* self = const_cast<VGFBackend*>(this);
     const std::lock_guard<std::mutex> lock(mutex_);
     ET_LOG(Debug, "Entered VGF init");
+    const auto registration_name =
+        context.get_runtime_spec<const char*>(kExternalIOOption);
+    if (!registration_name.ok() && registration_name.error() != Error::NotFound)
+      return registration_name.error();
+    if (registration_name.ok() &&
+        (!context.method_meta() ||
+         !context.method_meta()->is_direct_static_delegate("VgfBackend")))
+      return Error::NotSupported;

     auto resolved = resolve_vgf_shared_device_state(context);
     if (!resolved.ok()) {
@@ -674,6 +1119,20 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
                      : host_memory_import_capabilities_,
         shared_state);

+    if (registration_name.ok()) {
+      auto claimed = claim_external_io(registration_name.get(), repr);
+      if (!claimed.ok()) {
+        repr->~VgfRepr();
+        self->release_basics_if_unused();
+        return claimed.error();
+      }
+      repr->load_registration = std::move(claimed.get());
+      init_device_owner = shared_state ? repr->shared_device_owner() : self->retain_device_locked();
+      repr->load_context = {
+          repr->prepared_context(),
+          init_device_owner};
+    }
+
 #ifdef ET_EVENT_TRACER_ENABLED
     event_tracer_end_profiling_delegate(event_tracer, allocate_repr_event);

@@ -701,7 +1160,11 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
 #endif
       ET_LOG(Error, "Failed to process VGF blob.");
       // The runtime never receives this handle, so it cannot destroy it.
+      repr->wait_for_completion_locked();
+      deferred_owners = repr->take_registered_owners();
+      deferred_registration = std::move(repr->load_registration);
       repr->~VgfRepr();
+      release_external_io(repr);
       self->release_basics_if_unused();
       return Error::Internal;
     }
@@ -742,12 +1205,33 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
     // Lock order: mutex_ -> shared queue mutex, never the reverse.
     // VgfRepr takes the queue mutex only for VkQueue operations.
     VgfRepr* repr = static_cast<VgfRepr*>(handle);
+    for (const auto& entry : mapped_boundary_reprs_) {
+      if (entry.repr == repr && entry.prepared_owner)
+        return Error::InvalidState;
+    }
     if (!repr->is_execution_valid()) {
       ET_LOG(
           Error,
           "VGF representation is no longer executable after terminal teardown");
       return Error::Internal;
     }
+    if (repr->load_registration) {
+      if (args.size() != repr->model_input_count + repr->model_output_count)
+        return Error::InvalidArgument;
+      for (size_t i = 0; i < args.size(); ++i) {
+        const int io = i < repr->model_input_count
+            ? repr->model_input_io_index[i]
+            : repr->model_output_io_index[i - repr->model_input_count];
+        if (!args[i] || !args[i]->isTensor() ||
+            args[i]->toTensor().nbytes() != repr->IOs[io].allocation_size)
+          return Error::InvalidArgument;
+      }
+      if (!repr->execute_vgf(event_tracer)) {
+        repr->invalidate_execution_state();
+        return Error::Internal;
+      }
+      return Error::Ok;
+    }
     const size_t input_count = repr->model_input_count;
     const size_t output_count = repr->model_output_count;
     ET_LOG(
@@ -1198,11 +1682,18 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
     if (handle == nullptr) {
       return;
     }
+    std::vector<std::shared_ptr<void>> deferred_owners;
+    std::shared_ptr<const VgfExternalIORegistration> deferred_registration;
     auto* self = const_cast<VGFBackend*>(this);
-    const std::lock_guard<std::mutex> lock(mutex_);
+    std::unique_lock<std::mutex> lock(mutex_);
     ET_CHECK_MSG(live_delegates_ > 0, "Unbalanced VGF delegate destruction");
     VgfRepr* repr = static_cast<VgfRepr*>(handle);
     const bool legacy_device = !repr->uses_shared_device();
+    for (const auto& entry : mapped_boundary_reprs_) {
+      ET_CHECK_MSG(
+          entry.repr != repr || entry.prepared_owner == nullptr,
+          "Cannot destroy a Method while a prepared VGF lease owns it");
+    }
     // destroy() already holds mutex_; unregister before freeing the IO.
     self->mapped_boundary_reprs_.erase(
         std::remove_if(
@@ -1212,9 +1703,20 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
               return entry.repr == repr;
             }),
         self->mapped_boundary_reprs_.end());
-    // A failed execution may have submitted work without completing its
-    // fence wait. Drain it before freeing any per-delegate resources.
+    // Other prepared graphs may be pending on externally supplied dependencies.
+    // Do not wait for their work while destroying this completed Method.
+    if (repr->has_pending_submission()) {
+      lock.unlock();
+      const auto result =
+          repr->wait_prepared(std::numeric_limits<uint64_t>::max());
+      lock.lock();
+      if (result != VK_SUCCESS)
+        repr->drain_prepared_error();
+    }
+    deferred_owners = repr->take_registered_owners();
+    deferred_registration = std::move(repr->load_registration);
     repr->~VgfRepr();
+    release_external_io(repr);
     --self->live_delegates_;
     if (legacy_device) {
       ET_CHECK_MSG(
@@ -1225,11 +1727,17 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
   }

  private:
-  // Call only with mutex_ held, after destroying the last VgfRepr (or
-  // when a probe/initialization failed without publishing a handle).
-  // Any submitted work must have been drained before freeing the repr.
+  std::shared_ptr<void> retain_device_locked() {
+    ++live_device_leases_;
+    return std::shared_ptr<void>(new uint8_t(0), [this](void* p) {
+      delete static_cast<uint8_t*>(p);
+      const std::lock_guard<std::mutex> lock(mutex_);
+      --live_device_leases_;
+      release_basics_if_unused();
+    });
+  }
   void release_basics_if_unused() {
-    if (live_legacy_delegates_ != 0) {
+    if (live_legacy_delegates_ != 0 || live_device_leases_ != 0) {
       return;
     }
     if (vk_command_pool != VK_NULL_HANDLE) {
@@ -1261,6 +1769,7 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
     const executorch::runtime::MemoryAllocator* method_allocator = nullptr;
     VgfRepr* repr = nullptr;
     uint64_t generation = 0;
+    const PreparedDriver* prepared_owner = nullptr;
   };

   mutable std::mutex mutex_;
@@ -1269,6 +1778,7 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
   uint64_t next_mapped_boundary_generation_ = 1;
   size_t live_delegates_ = 0;
   size_t live_legacy_delegates_ = 0;
+  size_t live_device_leases_ = 0;
   VkInstance vk_instance = VK_NULL_HANDLE;
   VkPhysicalDevice vk_physical_device = VK_NULL_HANDLE;
   VkDevice vk_device = VK_NULL_HANDLE;
@@ -1282,6 +1792,27 @@ class VGFBackend final : public ::executorch::runtime::BackendInterface {
   bool is_initialized_ = false;
 };

+VgfPreparedMethodResources::VgfPreparedMethodResources() = default;
+VgfPreparedMethodResources::~VgfPreparedMethodResources() = default;
+VgfPreparedMethodResources::VgfPreparedMethodResources(
+    VgfPreparedMethodResources&&) noexcept = default;
+
+Result<VgfPreparedExecution> prepare_vgf_method(
+    VgfPreparedMethodResources resources) {
+  auto owner =
+      std::make_shared<VgfPreparedMethodResources>(std::move(resources));
+  if (!owner->backing_owner || !owner->method)
+    return Error::InvalidArgument;
+  const auto* backend = static_cast<const VGFBackend*>(
+      executorch::runtime::get_backend_class("VgfBackend"));
+  if (!backend)
+    return Error::NotFound;
+  auto driver = backend->acquire_prepared(*owner->method);
+  if (!driver.ok())
+    return driver.error();
+  return make_vgf_prepared_execution(std::move(driver.get()), std::move(owner));
+}
+
 // cppcheck-suppress unusedFunction
 executorch::runtime::Error get_vgf_mapped_boundary_buffer(
     const executorch::runtime::MemoryAllocator* method_allocator,
@@ -1521,6 +2052,9 @@ VkResult vkml_allocate_basics(
       .pQueuePriorities = &qp,
   };

+  const bool prepared_graphics = env_flag_enabled("ET_VGF_PREPARED_GRAPHICS");
+  VkPhysicalDeviceCustomBorderColorFeaturesEXT available_border{
+      VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_CUSTOM_BORDER_COLOR_FEATURES_EXT};
   // Query features
   VkPhysicalDeviceTensorFeaturesARM available_tensor{};
   available_tensor.sType =
@@ -1562,7 +2096,17 @@ VkResult vkml_allocate_basics(
       .sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,
       .pNext = available_features_pnext,
   };
+  if (prepared_graphics) {
+    // Preserve the upstream Vulkan 1.3 and tensor feature queries.
+    available_border.pNext = available_bfloat16.pNext;
+    available_bfloat16.pNext = &available_border;
+  }
   vkGetPhysicalDeviceFeatures2(*physical_device, &available_2);
+  if (prepared_graphics &&
+      (!available_border.customBorderColors ||
+       !available_2.features.fragmentStoresAndAtomics ||
+       !available_12.shaderFloat16))
+    return VK_ERROR_FEATURE_NOT_PRESENT;

   if (!vgf_data_graph_features_supported(available_graph)) {
     ET_LOG(
@@ -1876,6 +2420,23 @@ VkResult vkml_allocate_basics(
     }
   }

+  VkPhysicalDeviceCustomBorderColorFeaturesEXT enable_border{
+      VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_CUSTOM_BORDER_COLOR_FEATURES_EXT};
+  if (prepared_graphics) {
+    const bool supported =
+        std::any_of(available.begin(), available.end(), [](const auto& e) {
+          return std::strcmp(
+                     e.extensionName,
+                     VK_EXT_CUSTOM_BORDER_COLOR_EXTENSION_NAME) == 0;
+        });
+    if (!supported)
+      return VK_ERROR_EXTENSION_NOT_PRESENT;
+    requested_exts.push_back(VK_EXT_CUSTOM_BORDER_COLOR_EXTENSION_NAME);
+    enable_border.customBorderColors = VK_TRUE;
+    enable_border.pNext = features_13.pNext;
+    features_13.pNext = &enable_border;
+    device_features.fragmentStoresAndAtomics = VK_TRUE;
+  }
   // Create the device with our subset of features
   VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, nullptr};
   dci.queueCreateInfoCount = 1;
diff --git a/backends/arm/runtime/VGFCommandStream.h b/backends/arm/runtime/VGFCommandStream.h
index 0b52665..775bf8d 100644
--- a/backends/arm/runtime/VGFCommandStream.h
+++ b/backends/arm/runtime/VGFCommandStream.h
@@ -6,9 +6,7 @@
  */
 #pragma once

-#include <cstdint>
-
-#include <executorch/backends/vulkan/runtime/vk_api/vk_api.h>
+#include <executorch/backends/arm/runtime/VGFDeviceContext.h>

 #if defined(__GNUC__) || defined(__clang__)
 #define VGF_FUSED_STREAM_API __attribute__((visibility("default")))
@@ -27,12 +25,6 @@ namespace executorch::backends::vgf {
 // pool for this device/family, rather than mutating VGF's command pool.
 // Both commands must remain valid through the return of Method::execute().
 // The caller is responsible for producer->VGF and VGF->consumer barriers.
-struct VgfFusedDeviceContext {
-  VkPhysicalDevice physical_device = VK_NULL_HANDLE;
-  VkDevice device = VK_NULL_HANDLE;
-  uint32_t queue_family_index = UINT32_MAX;
-};
-
 using VgfPrepareFrameCommands = bool (*)(
     void* user_data,
     const VgfFusedDeviceContext& context,
diff --git a/backends/arm/runtime/VGFDeviceContext.h b/backends/arm/runtime/VGFDeviceContext.h
new file mode 100644
index 0000000..de5a0cd
--- /dev/null
+++ b/backends/arm/runtime/VGFDeviceContext.h
@@ -0,0 +1,18 @@
+/* Copyright 2026 Arm Limited and/or its affiliates.
+ * SPDX-License-Identifier: BSD-3-Clause
+ */
+#pragma once
+#include <executorch/backends/vulkan/runtime/vk_api/vk_api.h>
+#include <cstdint>
+
+namespace executorch::backends::vgf {
+// Borrowed device identity, not ownership or permission to submit on VGF's
+// queue. Retain an explicit device or graph lease while accessing these
+// handles. Keep the original type identity for existing fused-command clients.
+struct VgfFusedDeviceContext {
+  VkPhysicalDevice physical_device = VK_NULL_HANDLE;
+  VkDevice device = VK_NULL_HANDLE;
+  uint32_t queue_family_index = UINT32_MAX;
+};
+using VgfDeviceContext = VgfFusedDeviceContext;
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/runtime/VGFExternalIO.cpp b/backends/arm/runtime/VGFExternalIO.cpp
new file mode 100644
index 0000000..fe6de01
--- /dev/null
+++ b/backends/arm/runtime/VGFExternalIO.cpp
@@ -0,0 +1,112 @@
+/* Copyright 2026 Arm Limited and/or its affiliates.
+ * SPDX-License-Identifier: BSD-3-Clause
+ */
+#include <executorch/backends/arm/runtime/VGFExternalIO.h>
+#include <executorch/runtime/backend/options.h>
+#include <cstring>
+#include <map>
+#include <mutex>
+#include <set>
+#include <string>
+
+namespace executorch::backends::vgf {
+using executorch::runtime::Error;
+using executorch::runtime::Result;
+namespace {
+struct Entry {
+  std::shared_ptr<const VgfExternalIORegistration> registration;
+  const void* owner = nullptr;
+};
+struct Registry {
+  std::mutex mutex;
+  std::map<std::string, Entry> entries;
+};
+Registry& registry() {
+  static auto* r = new Registry;
+  return *r;
+}
+bool valid_name(const char* name) {
+  return name && name[0] &&
+      std::strlen(name) < executorch::runtime::kMaxOptionValueLength;
+}
+} // namespace
+Error register_external_io(
+    const char* name,
+    VgfExternalIORegistration registration) {
+  if (!valid_name(name) || !registration.allocate ||
+      registration.bindings.empty())
+    return Error::InvalidArgument;
+  std::set<std::pair<SlotType, size_t>> seen;
+  for (const auto& b : registration.bindings) {
+    if ((b.slot != SlotType::Input && b.slot != SlotType::Output) ||
+        !seen.emplace(b.slot, b.index).second)
+      return Error::InvalidArgument;
+    if (b.target != ExternalIOTarget::Tensor)
+      return Error::NotSupported;
+    const auto& e = b.expected;
+    if ((e.format != VK_FORMAT_R8_SINT && e.format != VK_FORMAT_R8_UINT) ||
+        e.shape.empty() || !e.bytes ||
+        !(e.usage & VK_BUFFER_USAGE_STORAGE_BUFFER_BIT))
+      return Error::InvalidArgument;
+    size_t bytes = 1;
+    for (const auto d : e.shape) {
+      if (d <= 0 || size_t(d) > SIZE_MAX / bytes)
+        return Error::InvalidArgument;
+      bytes *= size_t(d);
+    }
+    if (bytes != e.bytes)
+      return Error::InvalidArgument;
+  }
+  auto value = std::make_shared<const VgfExternalIORegistration>(
+      std::move(registration));
+  auto& r = registry();
+  const std::lock_guard<std::mutex> lock(r.mutex);
+  if (r.entries.count(name))
+    return Error::InvalidState;
+  r.entries.emplace(name, Entry{std::move(value), nullptr});
+  return Error::Ok;
+}
+Error unregister_external_io(const char* name) {
+  if (!valid_name(name))
+    return Error::InvalidArgument;
+  // User data can release device leases or re-enter registration on
+  // destruction.
+  std::shared_ptr<const VgfExternalIORegistration> retired;
+  auto& r = registry();
+  {
+    const std::lock_guard<std::mutex> lock(r.mutex);
+    auto it = r.entries.find(name);
+    if (it == r.entries.end())
+      return Error::NotFound;
+    if (it->second.owner)
+      return Error::InvalidState;
+    retired = std::move(it->second.registration);
+    r.entries.erase(it);
+  }
+  return Error::Ok;
+}
+Result<std::shared_ptr<const VgfExternalIORegistration>> claim_external_io(
+    const char* name,
+    const void* owner) {
+  if (!valid_name(name) || !owner)
+    return Error::InvalidArgument;
+  auto& r = registry();
+  const std::lock_guard<std::mutex> lock(r.mutex);
+  auto it = r.entries.find(name);
+  if (it == r.entries.end())
+    return Error::NotFound;
+  if (it->second.owner)
+    return Error::InvalidState;
+  it->second.owner = owner;
+  return it->second.registration;
+}
+void release_external_io(const void* owner) {
+  if (!owner)
+    return;
+  auto& r = registry();
+  const std::lock_guard<std::mutex> lock(r.mutex);
+  for (auto& entry : r.entries)
+    if (entry.second.owner == owner)
+      entry.second.owner = nullptr;
+}
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/runtime/VGFExternalIO.h b/backends/arm/runtime/VGFExternalIO.h
new file mode 100644
index 0000000..0f074cc
--- /dev/null
+++ b/backends/arm/runtime/VGFExternalIO.h
@@ -0,0 +1,42 @@
+/* Copyright 2026 Arm Limited and/or its affiliates.
+ * SPDX-License-Identifier: BSD-3-Clause
+ */
+#pragma once
+#include <executorch/backends/arm/runtime/VGFResourceBinding.h>
+#include <executorch/runtime/core/result.h>
+
+namespace executorch::backends::vgf {
+inline constexpr char kExternalIOOption[] = "external_io";
+struct VgfAllocationContext {
+  VgfDeviceContext device;
+  std::shared_ptr<void> device_owner;
+};
+// Called during Method construction under VGF's initialization mutex. Only
+// allocate/return resources: do not re-enter ET/VGF or submit GPU work. Retain
+// the supplied device_owner in returned allocation owners. Never throw.
+using VgfAllocationCallback =
+    executorch::runtime::Result<VgfApplicationAllocation> (*)(
+        void*,
+        const VgfAllocationContext&,
+        SlotType,
+        size_t,
+        const VgfExternalIORequirements&) noexcept;
+struct VgfExternalIORegistration {
+  std::vector<VgfIOBindingRequest> bindings;
+  std::shared_ptr<void> user_data;
+  VgfAllocationCallback allocate = nullptr;
+};
+// Register before Method load; select the name with VgfBackend's external_io
+// runtime option. Exactly one direct-static VGF delegate can claim the set.
+// No load-time copies/fallback. Currently requires mapped, normal same-device
+// dense INT8 buffers, complete IO coverage and no mutable/aliased boundaries.
+executorch::runtime::Error register_external_io(
+    const char* name,
+    VgfExternalIORegistration registration);
+executorch::runtime::Error unregister_external_io(const char* name);
+// Backend lifecycle hooks. Unregistration/replacement is rejected while
+// claimed.
+executorch::runtime::Result<std::shared_ptr<const VgfExternalIORegistration>>
+claim_external_io(const char* name, const void* owner);
+void release_external_io(const void* owner);
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/runtime/VGFPreparedExecution.cpp b/backends/arm/runtime/VGFPreparedExecution.cpp
new file mode 100644
index 0000000..c0e7c91
--- /dev/null
+++ b/backends/arm/runtime/VGFPreparedExecution.cpp
@@ -0,0 +1,410 @@
+/*
+ * Copyright 2026 Arm Limited and/or its affiliates.
+ * This source code is licensed under the BSD-style license found in the
+ * LICENSE file in the root directory of this source tree.
+ */
+#include <executorch/backends/arm/runtime/VGFPreparedExecutionInternal.h>
+
+#include <algorithm>
+#include <limits>
+#include <mutex>
+
+namespace executorch::backends::vgf {
+using executorch::runtime::Error;
+using executorch::runtime::Result;
+
+namespace detail {
+enum class PreparedPhase { Ready, Pending, Complete, Failed };
+
+struct PreparedState {
+  // Driver must release its registration before Method/backing destruction.
+  std::shared_ptr<void> method_owner;
+  std::shared_ptr<void> frame_owner;
+  std::unique_ptr<PreparedDriver> driver;
+  std::mutex mutex;
+  PreparedPhase phase = PreparedPhase::Ready;
+  bool token_live = false;
+  bool binding_frozen = false;
+  bool external_bound = false;
+  VkResult failure = VK_SUCCESS;
+
+  ~PreparedState() {
+    driver->drain();
+  }
+
+  VkResult observe(VkResult result, VkResult incomplete) {
+    if (result == VK_SUCCESS) {
+      phase = PreparedPhase::Complete;
+    } else if (result != incomplete) {
+      phase = PreparedPhase::Failed;
+      failure = result;
+    }
+    return result;
+  }
+};
+} // namespace detail
+using detail::PreparedPhase;
+
+VgfPreparedExecution make_vgf_prepared_execution(
+    std::unique_ptr<detail::PreparedDriver> driver,
+    std::shared_ptr<void> method_owner) {
+  auto state = std::make_shared<detail::PreparedState>();
+  state->method_owner = std::move(method_owner);
+  state->external_bound = state->binding_frozen =
+      driver->has_external_bindings();
+  state->driver = std::move(driver);
+  return VgfPreparedExecution(std::move(state));
+}
+
+VgfPreparedExecution::VgfPreparedExecution(
+    std::shared_ptr<detail::PreparedState> state)
+    : state_(std::move(state)) {}
+
+VgfFusedDeviceContext VgfPreparedExecution::context() const noexcept {
+  return state_ ? state_->driver->context() : VgfFusedDeviceContext{};
+}
+
+VgfAllocationStats VgfPreparedExecution::allocation_stats() const {
+  if (!state_)
+    return {};
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  return state_->driver->allocation_stats();
+}
+
+VkInstance VgfPreparedExecution::instance() const noexcept {
+  return state_ ? state_->driver->instance() : VK_NULL_HANDLE;
+}
+namespace {
+Error check_slot_target(SlotType slot, ExternalIOTarget target) {
+  if (slot != SlotType::Input && slot != SlotType::Output)
+    return Error::InvalidArgument;
+  if (target == ExternalIOTarget::Staging)
+    return Error::NotSupported;
+  return target == ExternalIOTarget::Tensor ? Error::Ok
+                                            : Error::InvalidArgument;
+}
+} // namespace
+
+Result<VgfIORequirements> VgfPreparedExecution::describe_io(
+    SlotType slot,
+    size_t index,
+    ExternalIOTarget target) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->token_live || state_->phase == PreparedPhase::Failed)
+    return Error::InvalidState;
+  const auto status = check_slot_target(slot, target);
+  if (status != Error::Ok)
+    return status;
+  return state_->driver->describe_io(slot == SlotType::Input, index);
+}
+
+Result<VgfIOBindingSet> VgfPreparedExecution::acquire_io_bindings(
+    const VgfIOBindingSetRequest& request) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->token_live || state_->phase == PreparedPhase::Failed)
+    return Error::InvalidState;
+  const auto context = state_->driver->context();
+  if (!context.device || context.device != request.expected_device ||
+      context.queue_family_index != request.expected_queue_family_index ||
+      request.bindings.empty())
+    return Error::InvalidArgument;
+  std::vector<VgfIORequirements> descriptions;
+  for (auto it = request.bindings.begin(); it != request.bindings.end(); ++it) {
+    const auto status = check_slot_target(it->slot, it->target);
+    if (status != Error::Ok)
+      return status;
+    if (std::any_of(request.bindings.begin(), it, [&](const auto& previous) {
+          return previous.slot == it->slot && previous.index == it->index;
+        }))
+      return Error::InvalidArgument;
+    auto actual =
+        state_->driver->describe_io(it->slot == SlotType::Input, it->index);
+    if (!actual.ok())
+      return actual.error();
+    const auto& expected = it->expected;
+    if (!expected.bytes || expected.shape.empty() ||
+        expected.format == VK_FORMAT_UNDEFINED || !expected.usage ||
+        expected.bytes != actual->bytes || expected.shape != actual->shape ||
+        expected.format != actual->format || (expected.usage & ~actual->usage))
+      return Error::InvalidArgument;
+    descriptions.push_back(std::move(actual.get()));
+  }
+  VgfIOBindingSet result;
+  result.context = context;
+  result.bindings.reserve(request.bindings.size());
+  for (size_t i = 0; i < request.bindings.size(); ++i) {
+    const auto& binding = request.bindings[i];
+    auto view = state_->driver->gpu_buffer(
+        binding.slot == SlotType::Input, binding.index);
+    if (!view.ok())
+      return view.error();
+    const auto& description = descriptions[i];
+    if (!view->buffer || !view->memory || view->image_only ||
+        view->bytes != description.bytes || view->shape != description.shape ||
+        view->format != description.format ||
+        view->memory_allocation_bytes < view->bytes ||
+        (binding.expected.usage & ~view->usage))
+      return Error::Internal;
+    // Current exports are isolated dense buffer aliases (possibly with nonzero
+    // allocation offsets). Do not
+    // allow two logical tensors to share an allocation without an alias
+    // contract.
+    for (const auto& previous : result.bindings)
+      if (previous.resource.memory == view->memory ||
+          previous.resource.buffer == view->buffer)
+        return Error::NotSupported;
+    view->owner = state_;
+    result.bindings.push_back(
+        {binding.slot, binding.index, binding.target, std::move(view.get())});
+  }
+  state_->binding_frozen = true;
+  return result;
+}
+
+std::shared_ptr<void> VgfPreparedExecution::retain_device() const {
+  return state_ ? state_->driver->retain_device() : std::shared_ptr<void>{};
+}
+Result<VgfExternalIORequirements> VgfPreparedExecution::describe_external_io(
+    SlotType slot,
+    size_t index) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->token_live || state_->phase == PreparedPhase::Failed)
+    return Error::InvalidState;
+  if (slot != SlotType::Input && slot != SlotType::Output)
+    return Error::InvalidArgument;
+  return state_->driver->describe_external_io(slot == SlotType::Input, index);
+}
+Error VgfPreparedExecution::bind_external_io(
+    const VgfExternalIOBindingSetRequest& request) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->binding_frozen || state_->token_live ||
+      state_->phase != PreparedPhase::Ready)
+    return Error::InvalidState;
+  const auto ctx = state_->driver->context();
+  if (!ctx.device || ctx.device != request.expected_device ||
+      ctx.queue_family_index != request.expected_queue_family_index ||
+      request.bindings.empty())
+    return Error::InvalidArgument;
+  for (auto it = request.bindings.begin(); it != request.bindings.end(); ++it) {
+    const auto& b = it->binding;
+    auto status = check_slot_target(b.slot, b.target);
+    if (status != Error::Ok)
+      return status;
+    const auto& a = it->allocation;
+    if (!a.owner || a.owner.get() == state_.get() || !a.buffer || !a.memory ||
+        !a.allocation_bytes || !a.buffer_bytes || a.memory_type_index >= 32)
+      return Error::InvalidArgument;
+    if (a.dedicated || a.imported_memory || a.export_handle_types)
+      return Error::NotSupported;
+    for (auto prev = request.bindings.begin(); prev != it; ++prev) {
+      if (prev->binding.slot == b.slot && prev->binding.index == b.index)
+        return Error::InvalidArgument;
+      if (prev->allocation.memory == a.memory ||
+          prev->allocation.buffer == a.buffer)
+        return Error::NotSupported;
+    }
+    auto d = state_->driver->describe_io(b.slot == SlotType::Input, b.index);
+    if (!d.ok())
+      return d.error();
+    if (b.expected.shape != d->shape || b.expected.format != d->format ||
+        !b.expected.bytes || b.expected.bytes != d->bytes ||
+        !b.expected.usage || (b.expected.usage & ~d->usage) ||
+        (b.expected.usage & ~a.usage) ||
+        !(a.usage & VK_BUFFER_USAGE_STORAGE_BUFFER_BIT) ||
+        a.buffer_bytes < d->bytes)
+      return Error::InvalidArgument;
+  }
+  const auto status = state_->driver->bind_external_io(request);
+  if (status == Error::Ok) {
+    state_->binding_frozen = state_->external_bound = true;
+  } else if (status == Error::Internal) {
+    state_->phase = PreparedPhase::Failed;
+    state_->failure = VK_ERROR_UNKNOWN;
+  }
+  return status;
+}
+
+Result<VgfGpuBufferView> VgfPreparedExecution::gpu_buffer(
+    bool input,
+    size_t index) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->token_live || state_->phase == PreparedPhase::Failed)
+    return Error::InvalidState;
+  auto view = state_->driver->gpu_buffer(input, index);
+  if (view.ok()) {
+    view->owner = state_;
+    state_->binding_frozen = true;
+  }
+  return view;
+}
+Error VgfPreparedExecution::execute_commands(VkCommandBuffer command) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->token_live || state_->phase == PreparedPhase::Failed)
+    return Error::InvalidState;
+  if (!command)
+    return Error::InvalidArgument;
+  state_->binding_frozen = true;
+  auto result = state_->driver->execute_commands(command);
+  if (result != Error::Ok) {
+    state_->phase = PreparedPhase::Failed;
+    state_->failure = VK_ERROR_UNKNOWN;
+  }
+  return result;
+}
+
+std::shared_ptr<void> VgfPreparedExecution::retain_context() const noexcept {
+  return state_;
+}
+
+Result<VgfCompletion> VgfPreparedExecution::enqueue(
+    const VgfPreparedSubmit& request) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->token_live || state_->phase == PreparedPhase::Failed) {
+    return Error::InvalidState;
+  }
+  const auto ctx = state_->driver->context();
+  if (request.expected_device != ctx.device ||
+      request.expected_queue_family_index != ctx.queue_family_index ||
+      ctx.device == VK_NULL_HANDLE) {
+    return Error::InvalidArgument;
+  }
+  const bool external = request.producer != VK_NULL_HANDLE ||
+      request.consumer != VK_NULL_HANDLE || !request.waits.empty() ||
+      !request.signals.empty();
+  if (external && !request.resources)
+    return Error::InvalidArgument;
+  for (auto it = request.waits.begin(); it != request.waits.end(); ++it) {
+    const auto& wait = *it;
+    if (std::any_of(request.waits.begin(), it, [&](const auto& previous) {
+          return previous.semaphore == wait.semaphore;
+        }))
+      return Error::InvalidArgument;
+    if (wait.semaphore == VK_NULL_HANDLE || wait.stage_mask == 0)
+      return Error::InvalidArgument;
+  }
+  for (auto it = request.signals.begin(); it != request.signals.end(); ++it) {
+    const auto signal = *it;
+    if (std::find(request.signals.begin(), it, signal) != it)
+      return Error::InvalidArgument;
+    if (signal == VK_NULL_HANDLE)
+      return Error::InvalidArgument;
+  }
+  state_->binding_frozen = true;
+  state_->frame_owner = request.resources;
+  const auto result = state_->driver->submit(request);
+  if (result != VK_SUCCESS) {
+    state_->phase = PreparedPhase::Failed;
+    state_->failure = result;
+    // A failure is not permission to release potentially referenced objects.
+    state_->driver->drain();
+    state_->frame_owner.reset();
+    return Error::Internal;
+  }
+  state_->phase = PreparedPhase::Pending;
+  state_->token_live = true;
+  return VgfCompletion(state_);
+}
+
+Error VgfPreparedExecution::write_input(
+    size_t index,
+    const void* data,
+    size_t bytes) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->token_live || state_->phase == PreparedPhase::Failed)
+    return Error::InvalidState;
+  if (state_->external_bound)
+    return Error::NotSupported;
+  if (!data || bytes == 0)
+    return Error::InvalidArgument;
+  return state_->driver->transfer(true, index, const_cast<void*>(data), bytes);
+}
+
+Error VgfPreparedExecution::read_output(
+    size_t index,
+    void* data,
+    size_t bytes) {
+  if (!state_)
+    return Error::InvalidState;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->phase != PreparedPhase::Complete)
+    return Error::InvalidState;
+  if (state_->external_bound)
+    return Error::NotSupported;
+  if (!data || bytes == 0)
+    return Error::InvalidArgument;
+  return state_->driver->transfer(false, index, data, bytes);
+}
+
+VgfCompletion::VgfCompletion(std::shared_ptr<detail::PreparedState> state)
+    : state_(std::move(state)) {}
+VgfCompletion::~VgfCompletion() {
+  reset();
+}
+VgfCompletion::VgfCompletion(VgfCompletion&& other) noexcept
+    : state_(std::move(other.state_)) {}
+VgfCompletion& VgfCompletion::operator=(VgfCompletion&& other) noexcept {
+  if (this != &other) {
+    reset();
+    state_ = std::move(other.state_);
+  }
+  return *this;
+}
+
+VkResult VgfCompletion::poll() noexcept {
+  if (!state_)
+    return VK_ERROR_INITIALIZATION_FAILED;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->phase == PreparedPhase::Failed)
+    return state_->failure;
+  if (state_->phase == PreparedPhase::Complete)
+    return VK_SUCCESS;
+  return state_->observe(state_->driver->poll(), VK_NOT_READY);
+}
+
+VkResult VgfCompletion::wait(uint64_t timeout_ns) noexcept {
+  if (!state_)
+    return VK_ERROR_INITIALIZATION_FAILED;
+  const std::lock_guard<std::mutex> lock(state_->mutex);
+  if (state_->phase == PreparedPhase::Failed)
+    return state_->failure;
+  if (state_->phase == PreparedPhase::Complete)
+    return VK_SUCCESS;
+  return state_->observe(state_->driver->wait(timeout_ns), VK_TIMEOUT);
+}
+
+void VgfCompletion::reset() noexcept {
+  if (!state_)
+    return;
+  auto state = std::move(state_);
+  const std::lock_guard<std::mutex> lock(state->mutex);
+  if (state->phase == PreparedPhase::Pending) {
+    state->observe(
+        state->driver->wait(std::numeric_limits<uint64_t>::max()), VK_TIMEOUT);
+  }
+  if (state->phase != PreparedPhase::Complete) {
+    state->driver->drain();
+    state->phase = PreparedPhase::Failed;
+    if (state->failure == VK_SUCCESS)
+      state->failure = VK_ERROR_UNKNOWN;
+  }
+  state->frame_owner.reset();
+  state->token_live = false;
+}
+
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/runtime/VGFPreparedExecution.h b/backends/arm/runtime/VGFPreparedExecution.h
new file mode 100644
index 0000000..e7bb5b7
--- /dev/null
+++ b/backends/arm/runtime/VGFPreparedExecution.h
@@ -0,0 +1,148 @@
+/*
+ * Copyright 2026 Arm Limited and/or its affiliates.
+ * This source code is licensed under the BSD-style license found in the
+ * LICENSE file in the root directory of this source tree.
+ */
+#pragma once
+
+#include <memory>
+#include <vector>
+
+#include <executorch/backends/arm/runtime/VGFResourceBinding.h>
+#include <executorch/runtime/core/result.h>
+
+namespace executorch::runtime {
+class Method;
+class MemoryAllocator;
+} // namespace executorch::runtime
+
+namespace executorch::backends::vgf {
+namespace detail {
+struct PreparedState;
+class PreparedDriver;
+} // namespace detail
+
+// Must own the Program, loader/PTE bytes, MemoryManager and all allocator
+// storage used by method. Transfer exclusive Method ownership; do not retain
+// borrowed Method/mapping pointers. Member order keeps backing alive through
+// Method destruction. This prototype executes one static direct VGF call.
+struct VgfPreparedMethodResources {
+  std::shared_ptr<void> backing_owner;
+  std::unique_ptr<executorch::runtime::Method> method;
+  VgfPreparedMethodResources();
+  ~VgfPreparedMethodResources();
+  VgfPreparedMethodResources(VgfPreparedMethodResources&&) noexcept;
+  VgfPreparedMethodResources& operator=(VgfPreparedMethodResources&&) = delete;
+};
+
+struct VgfGpuWait {
+  VkSemaphore semaphore = VK_NULL_HANDLE;
+  VkPipelineStageFlags stage_mask = 0;
+};
+
+struct VgfPreparedSubmit {
+  VkDevice expected_device = VK_NULL_HANDLE;
+  uint32_t expected_queue_family_index = UINT32_MAX;
+  VkCommandBuffer producer = VK_NULL_HANDLE;
+  VkCommandBuffer consumer = VK_NULL_HANDLE;
+  // Binary semaphores only. The caller supplies barriers and any ownership
+  // transfers. Wait stages must cover the first dependent access.
+  std::vector<VgfGpuWait> waits;
+  std::vector<VkSemaphore> signals;
+  // Retains commands, semaphores and their referenced application resources
+  // until completion. Required when any external GPU objects are supplied.
+  std::shared_ptr<void> resources;
+};
+
+class VgfCompletion final {
+ public:
+  VgfCompletion() = default;
+  ~VgfCompletion();
+  VgfCompletion(VgfCompletion&&) noexcept;
+  VgfCompletion& operator=(VgfCompletion&&) noexcept;
+  VgfCompletion(const VgfCompletion&) = delete;
+  VgfCompletion& operator=(const VgfCompletion&) = delete;
+  VkResult poll() noexcept;
+  VkResult wait(uint64_t timeout_ns) noexcept;
+  // Destruction/reset drains unfinished work. It does not cancel GPU work.
+  void reset() noexcept;
+
+ private:
+  friend class VgfPreparedExecution;
+  explicit VgfCompletion(std::shared_ptr<detail::PreparedState> state);
+  std::shared_ptr<detail::PreparedState> state_;
+};
+
+class VgfPreparedExecution final {
+ public:
+  VgfPreparedExecution() = default;
+  VgfPreparedExecution(VgfPreparedExecution&&) noexcept = default;
+  VgfPreparedExecution& operator=(VgfPreparedExecution&&) noexcept = default;
+  VgfPreparedExecution(const VgfPreparedExecution&) = delete;
+  VgfPreparedExecution& operator=(const VgfPreparedExecution&) = delete;
+
+  executorch::runtime::Result<VgfCompletion> enqueue(
+      const VgfPreparedSubmit& request);
+  VgfFusedDeviceContext context() const noexcept;
+  VkInstance instance() const noexcept;
+  VgfAllocationStats allocation_stats() const;
+  // Capabilities describe implemented paths, not eligibility of every IO.
+  static VgfIOCapabilities io_capabilities() noexcept {
+    return {};
+  }
+  executorch::runtime::Result<VgfIORequirements> describe_io(
+      SlotType slot,
+      size_t index,
+      ExternalIOTarget target = ExternalIOTarget::Tensor);
+  // All-or-error returned set; rejects duplicates, metadata/context mismatch
+  // and overlapping storage. Internal view caches may survive a failed acquire.
+  // No acquisition while a token is live or after terminal execution failure.
+  executorch::runtime::Result<VgfIOBindingSet> acquire_io_bindings(
+      const VgfIOBindingSetRequest& request);
+  executorch::runtime::Result<VgfExternalIORequirements> describe_external_io(
+      SlotType slot,
+      size_t index);
+  // One-time, complete-boundary binding before any enqueue, auxiliary work or
+  // buffer export. No rebind/unbind. Failure after descriptor publication makes
+  // execution terminal. Retains allocation owners through Method destruction.
+  executorch::runtime::Error bind_external_io(
+      const VgfExternalIOBindingSetRequest& request);
+  // Device-only ownership, independent of this prepared graph. Use this in
+  // imported allocation owners; retain_context() would create a reference
+  // cycle.
+  std::shared_ptr<void> retain_device() const;
+  // Compatibility API for earlier local clients. New clients use typed sets.
+  executorch::runtime::Result<VgfGpuBufferView> gpu_buffer(
+      bool input,
+      size_t index);
+  // Synchronous auxiliary uploads/readback on the same serialized queue.
+  // No graph dispatch. The caller retains command resources through return.
+  executorch::runtime::Error execute_commands(VkCommandBuffer command);
+  // Imported allocation owners must use retain_device() instead.
+  // Keep this lease in application GPU resource owners so their destructors
+  // run before the borrowed device is released. Release completion tokens to
+  // retire frame resources even if they themselves retain this context lease.
+  std::shared_ptr<void> retain_context() const noexcept;
+
+  // Diagnostic host I/O with explicit copies/cache maintenance. Not a claim
+  // of direct GPU boundary sharing. CPU access is rejected while pending.
+  executorch::runtime::Error
+  write_input(size_t index, const void* data, size_t bytes);
+  executorch::runtime::Error
+  read_output(size_t index, void* data, size_t bytes);
+
+ private:
+  friend VgfPreparedExecution make_vgf_prepared_execution(
+      std::unique_ptr<detail::PreparedDriver>,
+      std::shared_ptr<void>);
+  explicit VgfPreparedExecution(std::shared_ptr<detail::PreparedState> state);
+  std::shared_ptr<detail::PreparedState> state_;
+};
+
+// Consumes resources on success and failure. The prepared object and each
+// completion token keep the loaded Method/backing alive. One outstanding
+// token per prepared graph; release it before submitting the next frame.
+executorch::runtime::Result<VgfPreparedExecution> prepare_vgf_method(
+    VgfPreparedMethodResources resources);
+
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/runtime/VGFPreparedExecutionInternal.h b/backends/arm/runtime/VGFPreparedExecutionInternal.h
new file mode 100644
index 0000000..764e637
--- /dev/null
+++ b/backends/arm/runtime/VGFPreparedExecutionInternal.h
@@ -0,0 +1,62 @@
+/*
+ * Copyright 2026 Arm Limited and/or its affiliates.
+ * This source code is licensed under the BSD-style license found in the
+ * LICENSE file in the root directory of this source tree.
+ */
+#pragma once
+#include <executorch/backends/arm/runtime/VGFPreparedExecution.h>
+
+namespace executorch::backends::vgf {
+namespace detail {
+// All calls are serialized by PreparedState. The driver must drain before
+// releasing GPU references, including after a failed submit or fence query.
+class PreparedDriver {
+ public:
+  virtual ~PreparedDriver() = default;
+  virtual bool has_external_bindings() const {
+    return false;
+  }
+  virtual VgfAllocationStats allocation_stats() const {
+    return {};
+  }
+  virtual VgfFusedDeviceContext context() const noexcept = 0;
+  virtual VkInstance instance() const noexcept {
+    return VK_NULL_HANDLE;
+  }
+  virtual executorch::runtime::Result<VgfIORequirements> describe_io(
+      bool,
+      size_t) {
+    return executorch::runtime::Error::NotSupported;
+  }
+  virtual executorch::runtime::Result<VgfGpuBufferView> gpu_buffer(
+      bool,
+      size_t) {
+    return executorch::runtime::Error::NotSupported;
+  }
+  virtual std::shared_ptr<void> retain_device() const {
+    return {};
+  }
+  virtual executorch::runtime::Result<VgfExternalIORequirements>
+  describe_external_io(bool, size_t) {
+    return executorch::runtime::Error::NotSupported;
+  }
+  virtual executorch::runtime::Error bind_external_io(
+      const VgfExternalIOBindingSetRequest&) {
+    return executorch::runtime::Error::NotSupported;
+  }
+  virtual executorch::runtime::Error execute_commands(VkCommandBuffer) {
+    return executorch::runtime::Error::NotSupported;
+  }
+  virtual VkResult submit(const VgfPreparedSubmit&) noexcept = 0;
+  virtual VkResult poll() noexcept = 0;
+  virtual VkResult wait(uint64_t timeout_ns) noexcept = 0;
+  virtual void drain() noexcept = 0;
+  virtual executorch::runtime::Error
+  transfer(bool input, size_t index, void* data, size_t bytes) noexcept = 0;
+};
+} // namespace detail
+
+VgfPreparedExecution make_vgf_prepared_execution(
+    std::unique_ptr<detail::PreparedDriver> driver,
+    std::shared_ptr<void> method_owner);
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/runtime/VGFResourceBinding.h b/backends/arm/runtime/VGFResourceBinding.h
new file mode 100644
index 0000000..7a48cc6
--- /dev/null
+++ b/backends/arm/runtime/VGFResourceBinding.h
@@ -0,0 +1,132 @@
+/*
+ * Copyright 2026 Arm Limited and/or its affiliates.
+ * This source code is licensed under the BSD-style license found in the
+ * LICENSE file in the root directory of this source tree.
+ */
+#pragma once
+
+#include <executorch/backends/arm/runtime/VGFDeviceContext.h>
+#include <cstddef>
+#include <memory>
+#include <vector>
+
+namespace executorch::backends::vgf {
+
+// Same slot/target vocabulary as Vulkan ExternalIO, backend-specific types.
+// Indices are delegate argument order. The prepared factory currently requires
+// an exact ordered Method/delegate boundary; no implicit output remapping.
+enum class SlotType : uint8_t { Input, Output };
+enum class ExternalIOTarget : uint8_t { Staging, Tensor };
+
+struct VgfIOCapabilities {
+  bool delegate_owned_tensor_buffers = true;
+  bool staging = false;
+  bool application_owned_buffers = true;
+  bool application_owned_images = false;
+  bool android_hardware_buffers = false;
+};
+
+// Dense physical tensor dimensions, not necessarily Method/NCHW dimensions.
+// Format is the compiled tensor VkFormat, including signedness. Quantization
+// scale/zero point remain the model/application contract. No
+// padding/conversion.
+struct VgfAllocationStats {
+  size_t owned_boundary_allocations = 0;
+  size_t owned_boundary_bytes = 0;
+  size_t application_boundary_bindings = 0;
+};
+
+struct VgfIORequirements {
+  std::vector<int64_t> shape;
+  VkFormat format = VK_FORMAT_UNDEFINED;
+  size_t bytes = 0;
+  VkBufferUsageFlags usage = 0;
+};
+
+// Borrowed storage; owner pins the Method, allocation and buffer view. Never
+// free/rebind handles. Access requires appropriate barriers/completion; CPU
+// access additionally requires cache maintenance. Keep owner until the last
+// external consumer completes, even after the graph's completion token retires.
+struct VgfGpuBufferView {
+  std::shared_ptr<void> owner;
+  VkBuffer buffer = VK_NULL_HANDLE;
+  VkDeviceMemory memory = VK_NULL_HANDLE;
+  void* mapped = nullptr;
+  size_t bytes = 0;
+  size_t memory_allocation_bytes = 0;
+  uint32_t memory_type_index = UINT32_MAX;
+  bool coherent = false;
+  bool image_only = false;
+  std::vector<int64_t> shape;
+  VkFormat format = VK_FORMAT_UNDEFINED;
+  VkBufferUsageFlags usage = 0;
+  VkDeviceSize memory_offset = 0;
+};
+
+struct VgfIOBindingRequest {
+  SlotType slot;
+  size_t index;
+  ExternalIOTarget target;
+  // Exact bytes/shape/format required by the consumer. usage is a required
+  // subset of the backend's advertised buffer usage. No wildcard matching.
+  VgfIORequirements expected;
+};
+
+struct VgfIOBinding {
+  SlotType slot;
+  size_t index;
+  ExternalIOTarget target;
+  VgfGpuBufferView resource;
+};
+
+struct VgfIOBindingSetRequest {
+  VkDevice expected_device = VK_NULL_HANDLE;
+  uint32_t expected_queue_family_index = UINT32_MAX;
+  std::vector<VgfIOBindingRequest> bindings;
+};
+
+// Acquires the current Tensor buffers after preparation: delegate-owned by
+// default, or application-owned after bind_external_io. A set belongs to one
+// prepared graph. Acquisition changes neither allocation nor submission policy.
+// Named load-time provider registration is declared separately in
+// VGFExternalIO.h.
+struct VgfIOBindingSet {
+  VgfDeviceContext context;
+  std::vector<VgfIOBinding> bindings;
+};
+
+// Normal same-device VkDeviceMemory only: no external-memory handles,
+// dedicated/protected allocations, sparse buffers or image storage. The caller
+// attests that buffer was bound to memory at memory_offset with this size/type;
+// Vulkan has no query that verifies that association. Immutable for the lease.
+struct VgfApplicationAllocation {
+  std::shared_ptr<void> owner;
+  VkBuffer buffer = VK_NULL_HANDLE;
+  VkDeviceMemory memory = VK_NULL_HANDLE;
+  VkDeviceSize allocation_bytes = 0;
+  VkDeviceSize memory_offset = 0;
+  VkDeviceSize buffer_bytes = 0;
+  uint32_t memory_type_index = UINT32_MAX;
+  VkBufferUsageFlags usage = 0;
+  bool dedicated = false;
+  bool imported_memory = false;
+  VkExternalMemoryHandleTypeFlags export_handle_types = 0;
+  // Optional whole-allocation mapping starting at offset zero. Must remain
+  // mapped until all retained owners release it. No automatic host IO copies.
+  void* mapped_base = nullptr;
+};
+struct VgfExternalIOBinding {
+  VgfIOBindingRequest binding;
+  VgfApplicationAllocation allocation;
+};
+struct VgfExternalIOBindingSetRequest {
+  VkDevice expected_device = VK_NULL_HANDLE;
+  uint32_t expected_queue_family_index = UINT32_MAX;
+  std::vector<VgfExternalIOBinding> bindings;
+};
+struct VgfExternalIORequirements {
+  VgfIORequirements tensor;
+  VkMemoryRequirements memory{};
+};
+
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/runtime/VGFResourceBindingInternal.h b/backends/arm/runtime/VGFResourceBindingInternal.h
new file mode 100644
index 0000000..494507e
--- /dev/null
+++ b/backends/arm/runtime/VGFResourceBindingInternal.h
@@ -0,0 +1,42 @@
+/* Copyright 2026 Arm Limited and/or its affiliates.
+ * SPDX-License-Identifier: BSD-3-Clause
+ */
+#pragma once
+#include <executorch/backends/arm/runtime/VGFResourceBinding.h>
+#include <executorch/runtime/core/error.h>
+
+namespace executorch::backends::vgf::detail {
+inline executorch::runtime::Error validate_application_memory(
+    const VgfApplicationAllocation& a,
+    const VkMemoryRequirements& tensor,
+    const VkMemoryRequirements& buffer,
+    const VkPhysicalDeviceMemoryProperties& properties,
+    bool requires_dedicated) {
+  using executorch::runtime::Error;
+  if (a.dedicated || a.imported_memory || a.export_handle_types ||
+      requires_dedicated)
+    return Error::NotSupported;
+  if (a.memory_type_index >= properties.memoryTypeCount ||
+      a.memory_type_index >= 32 || !tensor.alignment || !buffer.alignment ||
+      !tensor.size || !buffer.size)
+    return Error::InvalidArgument;
+  const auto bit = uint32_t(1) << a.memory_type_index;
+  if (!(tensor.memoryTypeBits & buffer.memoryTypeBits & bit) ||
+      (properties.memoryTypes[a.memory_type_index].propertyFlags &
+       (VK_MEMORY_PROPERTY_PROTECTED_BIT |
+        VK_MEMORY_PROPERTY_LAZILY_ALLOCATED_BIT)))
+    return Error::NotSupported;
+  if (a.memory_offset >= a.allocation_bytes ||
+      a.memory_offset % tensor.alignment ||
+      a.memory_offset % buffer.alignment ||
+      tensor.size > a.allocation_bytes - a.memory_offset ||
+      buffer.size > a.allocation_bytes - a.memory_offset ||
+      a.buffer_bytes > buffer.size)
+    return Error::InvalidArgument;
+  if (a.mapped_base &&
+      !(properties.memoryTypes[a.memory_type_index].propertyFlags &
+        VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT))
+    return Error::InvalidArgument;
+  return Error::Ok;
+}
+} // namespace executorch::backends::vgf::detail
diff --git a/backends/arm/runtime/VGFSetup.cpp b/backends/arm/runtime/VGFSetup.cpp
index f1a4f37..2aed9cd 100644
--- a/backends/arm/runtime/VGFSetup.cpp
+++ b/backends/arm/runtime/VGFSetup.cpp
@@ -13,6 +13,7 @@
 #include <executorch/backends/arm/runtime/VGFCommandStream.h>
 #include <executorch/backends/arm/runtime/VGFExecutionStats.h>
 #include <executorch/backends/arm/runtime/VGFMutableAlias.h>
+#include <executorch/backends/arm/runtime/VGFResourceBindingInternal.h>
 #include <executorch/backends/arm/runtime/VGFSetup.h>
 #include <executorch/backends/arm/runtime/VGFShapeUtils.h>
 #include <executorch/backends/arm/runtime/VGFValidation.h>
@@ -822,10 +823,82 @@ static bool find_memory_index(
       memory_type_out);
 }

+bool VgfRepr::allocate_registered_boundary(
+    size_t io_index,
+    const VgfIOBindingRequest& binding,
+    VkTensorARM tensor,
+    VkFormat format,
+    const std::vector<int64_t>& shape,
+    const std::vector<int64_t>& strides,
+    size_t bytes) {
+  const auto& expected = binding.expected;
+  if (expected.shape != shape || expected.format != format ||
+      expected.bytes != bytes)
+    return false;
+  size_t dense = 1;
+  for (size_t d = shape.size(); d-- > 0;) {
+    if (shape[d] <= 0 ||
+        (!strides.empty() &&
+         (strides.size() != shape.size() || strides[d] != int64_t(dense))) ||
+        size_t(shape[d]) > SIZE_MAX / dense)
+      return false;
+    dense *= size_t(shape[d]);
+  }
+  if (dense != bytes)
+    return false;
+  VkMemoryDedicatedRequirements td{
+      VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
+  VkMemoryRequirements2 tr{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &td};
+  VkTensorMemoryRequirementsInfoARM ti{
+      VK_STRUCTURE_TYPE_TENSOR_MEMORY_REQUIREMENTS_INFO_ARM};
+  ti.tensor = tensor;
+  vkGetTensorMemoryRequirementsARM(vk_device, &ti, &tr);
+  if (td.requiresDedicatedAllocation)
+    return false;
+  VgfExternalIORequirements requirements{expected, tr.memoryRequirements};
+  auto provided = load_registration->allocate(
+      load_registration->user_data.get(),
+      load_context,
+      binding.slot,
+      binding.index,
+      requirements);
+  if (!provided.ok())
+    return false;
+  // Retain before validation; release user owners outside the backend mutex
+  // even if load fails before the IO is published.
+  load_allocations.emplace_back(io_index, std::move(provided.get()));
+  const auto& a = load_allocations.back().second;
+  if (!a.owner || !a.buffer || !a.memory || !a.mapped_base ||
+      a.buffer_bytes < bytes || (expected.usage & ~a.usage) ||
+      !(a.usage & VK_BUFFER_USAGE_STORAGE_BUFFER_BIT))
+    return false;
+  for (size_t n = 0; n + 1 < load_allocations.size(); ++n)
+    if (load_allocations[n].second.memory == a.memory ||
+        load_allocations[n].second.buffer == a.buffer)
+      return false;
+  VkPhysicalDeviceMemoryProperties properties;
+  vkGetPhysicalDeviceMemoryProperties(vk_physical, &properties);
+  VkMemoryDedicatedRequirements bd{
+      VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
+  VkMemoryRequirements2 br{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &bd};
+  VkBufferMemoryRequirementsInfo2 bi{
+      VK_STRUCTURE_TYPE_BUFFER_MEMORY_REQUIREMENTS_INFO_2};
+  bi.buffer = a.buffer;
+  vkGetBufferMemoryRequirements2(vk_device, &bi, &br);
+  return detail::validate_application_memory(
+             a,
+             tr.memoryRequirements,
+             br.memoryRequirements,
+             properties,
+             bd.requiresDedicatedAllocation) == executorch::runtime::Error::Ok;
+}
+
 bool VgfRepr::map_persistent_io_memory() {
   unmap_persistent_io_memory();

   for (auto& io : IOs) {
+    if (io.application_mapped_base)
+      continue;
     // Cache maintenance cannot infer coherency from missing metadata.
     if (!io.memory_properties_known ||
         (io.memory_property_flags & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) == 0) {
@@ -893,7 +966,10 @@ void VgfRepr::unmap_persistent_io_memory() {
   persistent_mapped_memories.clear();

   for (auto& io : IOs) {
-    io.persistent_memory = nullptr;
+    io.persistent_memory = io.application_mapped_base
+        ? static_cast<uint8_t*>(io.application_mapped_base) +
+            io.application_memory_offset
+        : nullptr;
   }
 }

@@ -1298,13 +1374,14 @@ VkResult bind_tensor_memory_and_create_view(
     VkFormat format,
     VkTensorARM tensor,
     VkDeviceMemory memory,
-    VkTensorViewARM* tensor_view) {
+    VkTensorViewARM* tensor_view,
+    VkDeviceSize memory_offset = 0) {
   const VkBindTensorMemoryInfoARM bind_info = {
       .sType = VK_STRUCTURE_TYPE_BIND_TENSOR_MEMORY_INFO_ARM,
       .pNext = nullptr,
       .tensor = tensor,
       .memory = memory,
-      .memoryOffset = 0,
+      .memoryOffset = memory_offset,
   };
   VkResult result = vkBindTensorMemoryARM(device, 1, &bind_info);
   if (result != VK_SUCCESS) {
@@ -2071,6 +2148,28 @@ bool VgfRepr::process_vgf(
     }
   }

+  std::vector<int> registered_resource_bindings(IO_count, -1);
+  if (load_registration) {
+    if (!mutable_buffer_pairs.empty() ||
+        input_binding_count != serialized_model_input_count ||
+        load_registration->bindings.size() !=
+            serialized_model_input_count + serialized_model_output_count)
+      return false;
+    for (size_t n = 0; n < load_registration->bindings.size(); ++n) {
+      const auto& binding = load_registration->bindings[n];
+      const auto& indices = binding.slot == SlotType::Input
+          ? input_mrt_indices
+          : output_mrt_indices;
+      if (binding.index >= indices.size() ||
+          !indices[binding.index].has_value())
+        return false;
+      const auto resource = *indices[binding.index];
+      if (registered_resource_bindings[resource] != -1)
+        return false;
+      registered_resource_bindings[resource] = n;
+    }
+  }
+
   vector<uint32_t> alias_parents(IO_count);
   std::iota(alias_parents.begin(), alias_parents.end(), 0);
   auto find_alias_root = [&](uint32_t resource) {
@@ -2501,6 +2600,11 @@ bool VgfRepr::process_vgf(
           bool is_in = resource_decoder->getCategory(i) ==
               vgflib::ResourceCategory::INPUT;

+          if (load_registration &&
+              (resource_type != VK_DESCRIPTOR_TYPE_TENSOR_ARM ||
+               registered_resource_bindings[i] < 0 || e_size != 1 ||
+               uses_alias_group || image_aliasing))
+            return false;
           if (resource_type == VK_DESCRIPTOR_TYPE_TENSOR_ARM) {
             VkTensorARM tensor = VK_NULL_HANDLE;
             VkTensorViewARM tensor_view = VK_NULL_HANDLE;
@@ -2531,8 +2635,33 @@ bool VgfRepr::process_vgf(
             bool tensor_memory_properties_known = false;
             VkDeviceSize tensor_memory_allocation_size =
                 tensor_memory_requirements.memoryRequirements.size;
+            VgfApplicationAllocation application_allocation;
             auto* alias_backing = get_alias_backing();
-            if (alias_backing != nullptr) {
+            if (load_registration) {
+              const auto& binding =
+                  load_registration->bindings[registered_resource_bindings[i]];
+              if (!allocate_registered_boundary(
+                      IOs.size(),
+                      binding,
+                      tensor,
+                      resource_format,
+                      the_shape,
+                      the_stride,
+                      logical_byte_size)) {
+                destroy_tensor(vk_device, VK_NULL_HANDLE, tensor);
+                return false;
+              }
+              application_allocation = load_allocations.back().second;
+              tensor_memory = application_allocation.memory;
+              tensor_memory_type_index =
+                  application_allocation.memory_type_index;
+              tensor_memory_property_flags = memory_type_property_flags(
+                  vk_physical, tensor_memory_type_index);
+              tensor_memory_properties_known = true;
+              tensor_memory_allocation_size =
+                  application_allocation.allocation_bytes;
+              owns_memory = false;
+            } else if (alias_backing != nullptr) {
               if (!prepare_alias_memory(
                       tensor_memory_requirements,
                       "tensor",
@@ -2591,6 +2720,8 @@ bool VgfRepr::process_vgf(
                   tensor_memory_type_index != UINT32_MAX &&
                   (tensor_memory_property_flags &
                    VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) != 0;
+              ++owned_boundary_allocations;
+              owned_boundary_bytes += tensor_memory_allocation_size;
               ET_LOG(
                   Debug,
                   "VGF boundary tensor resource=%d memory_type=%u flags=0x%x "
@@ -2607,7 +2738,8 @@ bool VgfRepr::process_vgf(
                 resource_format,
                 tensor,
                 tensor_memory,
-                &tensor_view);
+                &tensor_view,
+                application_allocation.memory_offset);
             if (result != VK_SUCCESS) {
               if (owns_memory) {
                 vkFreeMemory(vk_device, tensor_memory, nullptr);
@@ -2641,6 +2773,11 @@ bool VgfRepr::process_vgf(
             // Method-boundary binding. Alias/image-backed resources keep
             // the existing import/copy behavior.
             IO& boundary_io = IOs.back();
+            boundary_io.tensor_format = resource_format;
+            boundary_io.application_mapped_base =
+                application_allocation.mapped_base;
+            boundary_io.application_memory_offset =
+                application_allocation.memory_offset;
             boundary_io.memory_allocation_size = tensor_memory_allocation_size;
             boundary_io.memory_type_index = tensor_memory_type_index;
             boundary_io.memory_property_flags = tensor_memory_property_flags;
@@ -4426,6 +4563,9 @@ bool VgfRepr::process_vgf(
       mutable_model_inputs,
       mutable_model_outputs,
       zero_copy_io_metadata);
+  if (load_registration &&
+      load_allocations.size() != load_registration->bindings.size())
+    return false;
   model_input_io_index = std::move(external_io.inputs);
   model_output_io_index = std::move(external_io.outputs);
   this->model_input_count = model_input_io_index.size();
@@ -4584,6 +4724,7 @@ bool VgfRepr::process_vgf(
       return false;
     }
     execute_submission_pending_ = false;
+    execute_submission_.reset_after_quiescence();
   }

   {
@@ -4865,7 +5006,7 @@ bool VgfRepr::flush_boundary_bindings(
   // replacement unsafe. A freshly-created fence may be unsignaled even though
   // no command buffer has ever been submitted, so VK_NOT_READY alone is not a
   // sufficient indication that execution is pending.
-  if (execute_submission_pending_) {
+  if (execute_submission_pending_ || execute_submission_.pending()) {
     if (vk_execute_fence == VK_NULL_HANDLE) {
       ET_LOG(
           Error,
@@ -4873,7 +5014,9 @@ bool VgfRepr::flush_boundary_bindings(
       return false;
     }

-    const VkResult fence_status = vkGetFenceStatus(vk_device, vk_execute_fence);
+    const VkResult fence_status = execute_submission_pending_
+        ? vkGetFenceStatus(vk_device, vk_execute_fence)
+        : execute_submission_.poll();
     if (fence_status == VK_NOT_READY) {
       ET_LOG(Error, "Cannot refresh VGF bindings while execution is pending");
       return false;
@@ -4890,6 +5033,7 @@ bool VgfRepr::flush_boundary_bindings(
     // Recover cleanly if a previous wait path did not observe completion but
     // the fence has since become signaled.
     execute_submission_pending_ = false;
+    execute_submission_.reset_after_quiescence();
   }

   VGF_PROFILE_SCOPE(event_tracer, "VGF_REFRESH_BOUNDARY_BINDINGS");
@@ -4982,11 +5126,16 @@ bool VgfRepr::record_execute_command_buffer(VkCommandBuffer command_buffer) {
     return false;
   }

-  // Sync what will be the data coming in from host
+  const char* graphics_env = std::getenv("ET_VGF_PREPARED_GRAPHICS");
+  const bool prepared_graphics =
+      graphics_env && std::strcmp(graphics_env, "1") == 0;
+  // Include shader producers/consumers only for opt-in GPU boundary sharing.
   VkMemoryBarrier2 barrier = {
       .sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER_2,
-      .srcStageMask = VK_PIPELINE_STAGE_2_HOST_BIT | vgf_execution_stage_mask(),
-      .srcAccessMask =
+      .srcStageMask =
+          (prepared_graphics ? VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT : 0) |
+          VK_PIPELINE_STAGE_2_HOST_BIT | vgf_execution_stage_mask(),
+      .srcAccessMask = (prepared_graphics ? VK_ACCESS_2_MEMORY_WRITE_BIT : 0) |
           VK_ACCESS_2_HOST_WRITE_BIT | vgf_execution_write_access_mask(),
       .dstStageMask =
           VK_PIPELINE_STAGE_2_TRANSFER_BIT | vgf_execution_stage_mask(),
@@ -5255,8 +5404,11 @@ bool VgfRepr::record_execute_command_buffer(VkCommandBuffer command_buffer) {
           VK_PIPELINE_STAGE_2_TRANSFER_BIT | vgf_execution_stage_mask(),
       .srcAccessMask =
           VK_ACCESS_2_TRANSFER_WRITE_BIT | vgf_execution_write_access_mask(),
-      .dstStageMask = VK_PIPELINE_STAGE_2_HOST_BIT,
-      .dstAccessMask = VK_ACCESS_2_HOST_READ_BIT,
+      .dstStageMask =
+          (prepared_graphics ? VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT : 0) |
+          VK_PIPELINE_STAGE_2_HOST_BIT,
+      .dstAccessMask = (prepared_graphics ? VK_ACCESS_2_MEMORY_READ_BIT : 0) |
+          VK_ACCESS_2_HOST_READ_BIT,
   };
   VkDependencyInfo dependency_info_2 = {
       .sType = VK_STRUCTURE_TYPE_DEPENDENCY_INFO,
@@ -5312,6 +5464,11 @@ bool VgfRepr::execute_vgf(executorch::runtime::EventTracer* event_tracer) {

   ET_LOG(Debug, "Executing vgf");

+  if (execute_submission_pending_ || execute_submission_.pending()) {
+    ET_LOG(Error, "Cannot resubmit VGF while execution is pending");
+    return false;
+  }
+
   if (!flush_boundary_bindings(event_tracer)) {
     ET_LOG(Error, "Failed to refresh VGF boundary descriptor bindings");
     return false;
@@ -5451,6 +5608,52 @@ bool VgfRepr::execute_vgf(executorch::runtime::EventTracer* event_tracer) {
   return true;
 }

+VkResult VgfRepr::enqueue_prepared(const VgfPreparedSubmit& request) {
+  if (!execution_valid_ || execute_submission_pending_ || execute_submission_.pending() ||
+      active_vgf_fused_stream || request.expected_device != vk_device ||
+      request.expected_queue_family_index != vk_queue_family_index ||
+      request.producer == vk_execute_cmd ||
+      request.consumer == vk_execute_cmd ||
+      (request.producer != VK_NULL_HANDLE &&
+       request.producer == request.consumer)) {
+    return VK_ERROR_INITIALIZATION_FAILED;
+  }
+  if (!flush_boundary_bindings())
+    return VK_ERROR_INITIALIZATION_FAILED;
+  std::array<VkCommandBuffer, 3> commands{};
+  uint32_t count = 0;
+  if (request.producer != VK_NULL_HANDLE)
+    commands[count++] = request.producer;
+  commands[count++] = vk_execute_cmd;
+  if (request.consumer != VK_NULL_HANDLE)
+    commands[count++] = request.consumer;
+  std::vector<VkSemaphore> waits;
+  std::vector<VkPipelineStageFlags> stages;
+  for (const auto& wait : request.waits) {
+    waits.push_back(wait.semaphore);
+    stages.push_back(wait.stage_mask);
+  }
+  VkSubmitInfo info{};
+  info.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO;
+  info.waitSemaphoreCount = static_cast<uint32_t>(waits.size());
+  info.pWaitSemaphores = waits.data();
+  info.pWaitDstStageMask = stages.data();
+  info.commandBufferCount = count;
+  info.pCommandBuffers = commands.data();
+  info.signalSemaphoreCount = static_cast<uint32_t>(request.signals.size());
+  info.pSignalSemaphores = request.signals.data();
+  auto submit = [&](VkQueue queue) {
+    return execute_submission_.submit(
+      vk_device,
+      queue,
+      vk_execute_fence,
+      info,
+      {vkResetFences, vkQueueSubmit, vkWaitForFences, vkGetFenceStatus});
+  };
+  return shared_device_state_ ? shared_device_state_->device->with_locked_queue(submit)
+                              : submit(vk_queue);
+}
+
 std::vector<VgfNeuralStatisticsSegmentContext>
 VgfRepr::get_neural_statistics_segment_contexts() const {
   std::vector<VgfNeuralStatisticsSegmentContext> contexts;
@@ -5535,7 +5738,7 @@ void VgfRepr::free_vgf() {
     vkDestroyFence(vk_device, vk_execute_fence, nullptr);
     vk_execute_fence = VK_NULL_HANDLE;
   }
-  execute_submission_pending_ = false;
+  execute_submission_.reset_after_quiescence();

   // Also safe for initialization failures and repeated free_vgf().
   if (vk_execute_cmd != VK_NULL_HANDLE) {
diff --git a/backends/arm/runtime/VGFSetup.h b/backends/arm/runtime/VGFSetup.h
index 7f2f268..c62916c 100644
--- a/backends/arm/runtime/VGFSetup.h
+++ b/backends/arm/runtime/VGFSetup.h
@@ -21,8 +21,11 @@ using executorch::runtime::CompileSpec;
 #include <volk.h>

 #include <executorch/backends/arm/runtime/VGFBoundaryIO.h>
+#include <executorch/backends/arm/runtime/VGFExternalIO.h>
 #include <executorch/backends/arm/runtime/VGFNeuralStatistics.h>
 #include <executorch/backends/arm/runtime/VGFSharedDevice.h>
+#include <executorch/backends/arm/runtime/VGFPreparedExecution.h>
+#include <executorch/backends/arm/runtime/VGFSubmission.h>
 #include <executorch/backends/arm/runtime/VGFVulkanFeatures.h>
 #include <executorch/backends/arm/runtime/VGFZeroCopy.h>
 #include <utility>
@@ -65,6 +68,9 @@ typedef struct IO {
   VkMemoryPropertyFlags memory_property_flags = 0;
   bool memory_properties_known = false;
   bool owned_mapped_boundary_eligible = false;
+  VkFormat tensor_format = VK_FORMAT_UNDEFINED;
+  void* application_mapped_base = nullptr;
+  VkDeviceSize application_memory_offset = 0;
 } IO;

 typedef struct PersistentMappedMemory {
@@ -150,6 +156,24 @@ class VgfRepr {
    * Execute the VGF we've previously processed.
    */
   bool execute_vgf(executorch::runtime::EventTracer* event_tracer = nullptr);
+  VkResult enqueue_prepared(const VgfPreparedSubmit& request);
+  bool has_pending_submission() const {
+    return execute_submission_.pending();
+  }
+  VkResult poll_prepared() {
+    return execute_submission_.poll();
+  }
+  VkResult wait_prepared(uint64_t timeout_ns) {
+    return execute_submission_.wait(timeout_ns);
+  }
+  void reset_prepared_after_idle() {
+    execute_submission_.reset_after_quiescence();
+  }
+  VkInstance prepared_instance() const noexcept { return vk_instance; }
+  VgfFusedDeviceContext prepared_context() const {
+    return {vk_physical, vk_device, vk_queue_family_index};
+  }
+
   /*
    * Free any allocations made in process_vgf.
    */
@@ -238,6 +262,27 @@ class VgfRepr {
   bool flush_io_host_writes(size_t io_index);
   bool invalidate_io_host_reads(size_t io_index);

+  std::shared_ptr<const VgfExternalIORegistration> load_registration;
+  VgfAllocationContext load_context;
+  std::vector<std::pair<size_t, VgfApplicationAllocation>> load_allocations;
+  size_t owned_boundary_allocations = 0;
+  size_t owned_boundary_bytes = 0;
+  std::vector<std::shared_ptr<void>> take_registered_owners() {
+    std::vector<std::shared_ptr<void>> owners;
+    for (auto& allocation : load_allocations)
+      owners.push_back(std::move(allocation.second.owner));
+    owners.push_back(std::move(load_context.device_owner));
+    return owners;
+  }
+  bool allocate_registered_boundary(
+      size_t io_index,
+      const VgfIOBindingRequest& binding,
+      VkTensorARM tensor,
+      VkFormat format,
+      const std::vector<int64_t>& shape,
+      const std::vector<int64_t>& strides,
+      size_t bytes);
+
   // Resource-management seam for execute().
   VgfZeroCopyImportResult try_import_zero_copy_candidate(
       size_t io_index,
@@ -252,6 +297,11 @@ class VgfRepr {
   // with this boundary IO. Selection itself is cheap; Vulkan descriptor writes
   // are deferred until flush_boundary_bindings().
   bool activate_imported_binding(size_t io_index);
+  // Prepared-only permanent application allocation binding. The prepared owner
+  // serializes lifecycle and retains the tensor view through graph destruction.
+  bool activate_prepared_external_view(size_t index, VkTensorViewARM view) {
+    return select_boundary_tensor_view(index, view, true);
+  }
   bool activate_owned_binding(size_t io_index);
   bool is_import_active(size_t io_index) const;

@@ -273,6 +323,20 @@ class VgfRepr {
   // work can still use them. The next execute_vgf() re-records the command
   // buffer through the existing dirty-binding path.

+  std::shared_ptr<void> shared_device_owner() const {
+    return shared_device_state_ ? shared_device_state_->device : nullptr;
+  }
+
+  VkResult drain_prepared_error() const {
+    const auto result = shared_device_state_
+        ? shared_device_state_->device->with_locked_queue(
+              [](VkQueue queue) { return vkQueueWaitIdle(queue); })
+        : vkDeviceWaitIdle(vk_device);
+    ET_CHECK_MSG(result == VK_SUCCESS || result == VK_ERROR_DEVICE_LOST,
+                 "VGF resource completion unknown");
+    return result;
+  }
+
   bool uses_shared_device() const {
     return static_cast<bool>(shared_device_state_);
   }
@@ -361,6 +425,7 @@ class VgfRepr {
   bool execute_submission_pending_ = false;
   VkResult wait_for_pending_execute();
   void invalidate_on_device_loss(VkResult result);
+  VgfSubmission execute_submission_;
   // Note: the vector of tensor memory is stored in IOs above

   bool record_execute_command_buffer(VkCommandBuffer command_buffer);
diff --git a/backends/arm/runtime/VGFSubmission.h b/backends/arm/runtime/VGFSubmission.h
new file mode 100644
index 0000000..0a4ec88
--- /dev/null
+++ b/backends/arm/runtime/VGFSubmission.h
@@ -0,0 +1,124 @@
+/*
+ * Copyright 2026 Arm Limited and/or its affiliates.
+ *
+ * This source code is licensed under the BSD-style license found in the
+ * LICENSE file in the root directory of this source tree.
+ */
+#pragma once
+
+#include <cstdint>
+
+#include <executorch/backends/vulkan/runtime/vk_api/vk_api.h>
+
+namespace executorch::backends::vgf {
+
+struct VgfSubmissionFunctions {
+  PFN_vkResetFences reset_fences = nullptr;
+  PFN_vkQueueSubmit queue_submit = nullptr;
+  PFN_vkWaitForFences wait_for_fences = nullptr;
+  PFN_vkGetFenceStatus get_fence_status = nullptr;
+};
+
+// Backend-internal submission state, not an owning asynchronous Method API.
+// The owner synchronizes queue access and retains all GPU resources until
+// completion or device-loss teardown. Destruction does not drain GPU work.
+class VgfSubmission final {
+ public:
+  VgfSubmission() = default;
+  VgfSubmission(const VgfSubmission&) = delete;
+  VgfSubmission& operator=(const VgfSubmission&) = delete;
+
+  VkResult submit(
+      VkDevice device,
+      VkQueue queue,
+      VkFence fence,
+      const VkSubmitInfo& info,
+      VgfSubmissionFunctions functions) noexcept {
+    if (pending_ || failure_ != VK_SUCCESS || device == VK_NULL_HANDLE ||
+        queue == VK_NULL_HANDLE || fence == VK_NULL_HANDLE ||
+        functions.reset_fences == nullptr ||
+        functions.queue_submit == nullptr ||
+        functions.wait_for_fences == nullptr ||
+        functions.get_fence_status == nullptr) {
+      return VK_ERROR_INITIALIZATION_FAILED;
+    }
+
+    submitted_ = false;
+    device_ = device;
+    fence_ = fence;
+    functions_ = functions;
+    VkResult result = functions_.reset_fences(device_, 1, &fence_);
+    if (result == VK_SUCCESS) {
+      result = functions_.queue_submit(queue, 1, &info, fence_);
+    }
+    if (result != VK_SUCCESS) {
+      failure_ = result;
+      return result;
+    }
+    submitted_ = true;
+    pending_ = true;
+    return VK_SUCCESS;
+  }
+
+  VkResult poll() noexcept {
+    if (failure_ != VK_SUCCESS) {
+      return failure_;
+    }
+    if (!submitted_) {
+      return VK_ERROR_INITIALIZATION_FAILED;
+    }
+    if (!pending_) {
+      return VK_SUCCESS;
+    }
+    return observe(functions_.get_fence_status(device_, fence_), VK_NOT_READY);
+  }
+
+  VkResult wait(uint64_t timeout_ns) noexcept {
+    if (failure_ != VK_SUCCESS) {
+      return failure_;
+    }
+    if (!submitted_) {
+      return VK_ERROR_INITIALIZATION_FAILED;
+    }
+    if (!pending_) {
+      return VK_SUCCESS;
+    }
+    return observe(
+        functions_.wait_for_fences(device_, 1, &fence_, VK_TRUE, timeout_ns),
+        VK_TIMEOUT);
+  }
+
+  bool pending() const noexcept {
+    return pending_;
+  }
+
+  // Only after the owner has established quiescence or completed terminal
+  // device-loss teardown. This does not cancel work or wait for completion.
+  void reset_after_quiescence() noexcept {
+    pending_ = false;
+    submitted_ = false;
+    failure_ = VK_SUCCESS;
+    device_ = VK_NULL_HANDLE;
+    fence_ = VK_NULL_HANDLE;
+    functions_ = {};
+  }
+
+ private:
+  VkResult observe(VkResult result, VkResult incomplete) noexcept {
+    if (result == VK_SUCCESS) {
+      pending_ = false;
+    } else if (result != incomplete) {
+      failure_ = result;
+    }
+    return result;
+  }
+
+  VkDevice device_ = VK_NULL_HANDLE;
+  VkFence fence_ = VK_NULL_HANDLE;
+  VgfSubmissionFunctions functions_{};
+  bool submitted_ = false;
+  bool pending_ = false;
+  VkResult failure_ = VK_SUCCESS;
+};
+
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/runtime/targets.bzl b/backends/arm/runtime/targets.bzl
index acdd0ec..e785a24 100644
--- a/backends/arm/runtime/targets.bzl
+++ b/backends/arm/runtime/targets.bzl
@@ -190,6 +190,8 @@ def define_common_targets():
             "VGFNeuralStatistics.cpp",
             "VGFSetup.cpp",
             "VGFValidation.cpp",
+            "VGFPreparedExecution.cpp",
+            "VGFExternalIO.cpp",
             "VGFZeroCopy.cpp",
             # Volk must be compiled directly into this target so its global
             # function-pointer variables live in the same linkage unit.
@@ -207,6 +209,14 @@ def define_common_targets():
             "VGFSetup.h",
             "VGFShapeUtils.h",
             "VGFValidation.h",
+            "VGFSubmission.h",
+            "VGFCommandStream.h",
+            "VGFDeviceContext.h",
+            "VGFPreparedExecution.h",
+            "VGFResourceBinding.h",
+            "VGFExternalIO.h",
+            "VGFResourceBindingInternal.h",
+            "VGFPreparedExecutionInternal.h",
             "VGFVulkanFeatures.h",
             "VGFZeroCopy.h",
             "VGFSharedDevice.h",
@@ -239,6 +249,8 @@ def define_common_targets():
         ],
         deps = [
             "//executorch/runtime/backend:interface",
+            "//executorch/runtime/core:core",
+            "//executorch/runtime/executor:program",
             "fbsource//third-party/pypi/ai-ml-sdk-vgf-library/0.11.0:vgf",
             "fbsource//third-party/vulkan-headers-1.4.343/v1.4.343/src:vulkan-headers",
         ],
diff --git a/backends/arm/test/targets.bzl b/backends/arm/test/targets.bzl
index 02b2c51..7ffc252 100644
--- a/backends/arm/test/targets.bzl
+++ b/backends/arm/test/targets.bzl
@@ -318,6 +318,29 @@ def define_arm_tests():
             ],
         )

+    if not runtime.is_oss and _ENABLE_VGF:
+        runtime.cxx_test(
+            name = "vgf_prepared_execution_test",
+            srcs = ["vgf_prepared_execution_test.cpp"],
+            deps = [
+                "//executorch/backends/arm/runtime:vgf_backend",
+                "//executorch/runtime/core:core",
+                "//executorch/runtime/executor:program",
+                "//executorch/schema:program",
+                "fbsource//third-party/vulkan-headers-1.4.343/v1.4.343/src:vulkan-headers",
+            ],
+        )
+
+    if not runtime.is_oss and _ENABLE_VGF:
+        runtime.cxx_test(
+            name = "vgf_submission_test",
+            srcs = ["vgf_submission_test.cpp"],
+            deps = [
+                "//executorch/backends/arm/runtime:vgf_backend",
+                "fbsource//third-party/vulkan-headers-1.4.343/v1.4.343/src:vulkan-headers",
+            ],
+        )
+
     if not runtime.is_oss and _ENABLE_VGF:
         runtime.cxx_test(
             name = "vgf_shape_utils_test",
diff --git a/backends/arm/test/vgf_prepared_execution_test.cpp b/backends/arm/test/vgf_prepared_execution_test.cpp
new file mode 100644
index 0000000..5c29777
--- /dev/null
+++ b/backends/arm/test/vgf_prepared_execution_test.cpp
@@ -0,0 +1,1041 @@
+/*
+ * Copyright 2026 Arm Limited and/or its affiliates.
+ * This source code is licensed under the BSD-style license found in the
+ * LICENSE file in the root directory of this source tree.
+ */
+#include <executorch/backends/arm/runtime/VGFExternalIO.h>
+#include <executorch/backends/arm/runtime/VGFPreparedExecutionInternal.h>
+#include <executorch/backends/arm/runtime/VGFResourceBindingInternal.h>
+#include <executorch/runtime/executor/method_meta.h>
+#include <executorch/schema/program_generated.h>
+#include <gtest/gtest.h>
+#include <functional>
+#include <future>
+#include <limits>
+#include <string>
+#include <thread>
+
+namespace executorch::backends::vgf {
+namespace {
+using executorch::runtime::Error;
+using executorch::runtime::Result;
+
+static Result<VgfApplicationAllocation> unused_allocator(
+    void*,
+    const VgfAllocationContext&,
+    SlotType,
+    size_t,
+    const VgfExternalIORequirements&) noexcept {
+  return Error::NotSupported;
+}
+static VgfExternalIORegistration registration() {
+  VgfExternalIORegistration r;
+  r.allocate = unused_allocator;
+  r.bindings.push_back(
+      {SlotType::Input,
+       0,
+       ExternalIOTarget::Tensor,
+       {{1, 4, 4, 4},
+        VK_FORMAT_R8_SINT,
+        64,
+        VK_BUFFER_USAGE_STORAGE_BUFFER_BIT}});
+  return r;
+}
+TEST(
+    VgfExternalRegistryTest,
+    ClaimPreventsReplacementUnregistrationAndSecondOwner) {
+  auto r = registration();
+  int a = 0, b = 0;
+  ASSERT_EQ(register_external_io("registry-single", r), Error::Ok);
+  ASSERT_TRUE(claim_external_io("registry-single", &a).ok());
+  EXPECT_EQ(register_external_io("registry-single", r), Error::InvalidState);
+  EXPECT_EQ(unregister_external_io("registry-single"), Error::InvalidState);
+  EXPECT_EQ(
+      claim_external_io("registry-single", &b).error(), Error::InvalidState);
+  release_external_io(&b);
+  EXPECT_EQ(unregister_external_io("registry-single"), Error::InvalidState);
+  release_external_io(&a);
+  EXPECT_TRUE(claim_external_io("registry-single", &b).ok());
+  release_external_io(&b);
+  EXPECT_EQ(unregister_external_io("registry-single"), Error::Ok);
+}
+TEST(VgfExternalRegistryTest, InvalidNamesCallbacksAndBindingsRejected) {
+  auto r = registration();
+  EXPECT_EQ(register_external_io("", r), Error::InvalidArgument);
+  EXPECT_EQ(register_external_io(nullptr, r), Error::InvalidArgument);
+  const std::string large(256, 'x');
+  EXPECT_EQ(register_external_io(large.c_str(), r), Error::InvalidArgument);
+  r.allocate = nullptr;
+  EXPECT_EQ(register_external_io("invalid", r), Error::InvalidArgument);
+  r = registration();
+  r.bindings.push_back(r.bindings[0]);
+  EXPECT_EQ(register_external_io("invalid", r), Error::InvalidArgument);
+  r = registration();
+  r.bindings[0].expected.bytes = 63;
+  EXPECT_EQ(register_external_io("invalid", r), Error::InvalidArgument);
+  r = registration();
+  r.bindings[0].target = ExternalIOTarget::Staging;
+  EXPECT_EQ(register_external_io("invalid", r), Error::NotSupported);
+}
+TEST(VgfExternalRegistryTest, RegistryAndClaimKeepUserDataUntilBothRelease) {
+  auto r = registration();
+  r.user_data = std::make_shared<int>(7);
+  std::weak_ptr<void> weak = r.user_data;
+  int owner = 0;
+  ASSERT_EQ(register_external_io("retained", std::move(r)), Error::Ok);
+  auto claim = claim_external_io("retained", &owner);
+  ASSERT_TRUE(claim.ok());
+  release_external_io(&owner);
+  EXPECT_EQ(unregister_external_io("retained"), Error::Ok);
+  EXPECT_FALSE(weak.expired());
+  claim.get().reset();
+  EXPECT_TRUE(weak.expired());
+}
+TEST(VgfExternalRegistryTest, UserDataDestructorRunsOutsideRegistryMutex) {
+  auto r = registration();
+  bool released = false;
+  r.user_data = std::shared_ptr<void>(new int(0), [&](void* p) {
+    delete static_cast<int*>(p);
+    EXPECT_EQ(
+        unregister_external_io("missing-on-destruction"), Error::NotFound);
+    released = true;
+  });
+  ASSERT_EQ(register_external_io("reentrant", std::move(r)), Error::Ok);
+  EXPECT_EQ(unregister_external_io("reentrant"), Error::Ok);
+  EXPECT_TRUE(released);
+}
+TEST(VgfExternalRegistryTest, ConcurrentClaimHasExactlyOneWinner) {
+  ASSERT_EQ(register_external_io("concurrent", registration()), Error::Ok);
+  int a = 0, b = 0;
+  auto fa = std::async(std::launch::async, [&] {
+    return claim_external_io("concurrent", &a).ok();
+  });
+  auto fb = std::async(std::launch::async, [&] {
+    return claim_external_io("concurrent", &b).ok();
+  });
+  EXPECT_NE(fa.get(), fb.get());
+  release_external_io(&a);
+  release_external_io(&b);
+  EXPECT_EQ(unregister_external_io("concurrent"), Error::Ok);
+}
+
+struct Observations {
+  std::function<void()> on_wait;
+  bool prebound = false;
+  int submits = 0;
+  int waits = 0;
+  int polls = 0;
+  int drains = 0;
+  int transfers = 0;
+  int auxiliary = 0;
+  int binds = 0;
+  Error bind_result = Error::Ok;
+  int descriptions = 0;
+  int exports = 0;
+  int export_failure_at = -1;
+  bool alias_resources = false;
+  bool invalid_export_format = false;
+  Error auxiliary_result = Error::Ok;
+  int drivers_destroyed = 0;
+  VkResult submit_result = VK_SUCCESS;
+  VkResult poll_result = VK_NOT_READY;
+  VkResult wait_result = VK_SUCCESS;
+  uint64_t timeout = 0;
+  size_t wait_count = 0;
+  size_t signal_count = 0;
+  std::vector<std::string> destruction;
+};
+
+class FakePreparedDriver final : public detail::PreparedDriver {
+ public:
+  explicit FakePreparedDriver(Observations& o) : o_(o) {}
+  ~FakePreparedDriver() override {
+    ++o_.drivers_destroyed;
+    o_.destruction.push_back("driver");
+  }
+  bool has_external_bindings() const override {
+    return o_.prebound;
+  }
+  VgfFusedDeviceContext context() const noexcept override {
+    return {VK_NULL_HANDLE, reinterpret_cast<VkDevice>(1), 2};
+  }
+  VkResult submit(const VgfPreparedSubmit& r) noexcept override {
+    ++o_.submits;
+    o_.wait_count = r.waits.size();
+    o_.signal_count = r.signals.size();
+    return o_.submit_result;
+  }
+  VkResult poll() noexcept override {
+    ++o_.polls;
+    return o_.poll_result;
+  }
+  VkResult wait(uint64_t timeout) noexcept override {
+    ++o_.waits;
+    o_.timeout = timeout;
+    if (o_.on_wait)
+      o_.on_wait();
+    return o_.wait_result;
+  }
+  void drain() noexcept override {
+    ++o_.drains;
+    o_.destruction.push_back("drain");
+  }
+  executorch::runtime::Result<VgfIORequirements> describe_io(
+      bool input,
+      size_t index) override {
+    ++o_.descriptions;
+    if (index >= (input ? 1u : 2u))
+      return Error::InvalidArgument;
+    return VgfIORequirements{
+        {1, 4, 4, 4},
+        VK_FORMAT_R8_SINT,
+        64,
+        VK_BUFFER_USAGE_STORAGE_BUFFER_BIT | VK_BUFFER_USAGE_TRANSFER_SRC_BIT};
+  }
+  executorch::runtime::Result<VgfGpuBufferView> gpu_buffer(
+      bool input,
+      size_t index) override {
+    if (o_.exports++ == o_.export_failure_at)
+      return Error::NotSupported;
+    VgfGpuBufferView view;
+    const uintptr_t key = o_.alias_resources ? 1 : (input ? 1 : index + 2);
+    view.buffer = reinterpret_cast<VkBuffer>(key);
+    view.memory = reinterpret_cast<VkDeviceMemory>(key);
+    view.bytes = view.memory_allocation_bytes = 64;
+    view.shape = {1, 4, 4, 4};
+    view.format =
+        o_.invalid_export_format ? VK_FORMAT_R8_UINT : VK_FORMAT_R8_SINT;
+    view.usage =
+        VK_BUFFER_USAGE_STORAGE_BUFFER_BIT | VK_BUFFER_USAGE_TRANSFER_SRC_BIT;
+    return view;
+  }
+  std::shared_ptr<void> retain_device() const override {
+    return std::make_shared<int>(5);
+  }
+  Error bind_external_io(
+      const VgfExternalIOBindingSetRequest& request) override {
+    ++o_.binds;
+    if (request.bindings.size() != 3)
+      return Error::InvalidArgument;
+    if (o_.bind_result == Error::Ok || o_.bind_result == Error::Internal)
+      for (const auto& b : request.bindings)
+        imported_owners_.push_back(b.allocation.owner);
+    return o_.bind_result;
+  }
+  Error execute_commands(VkCommandBuffer) override {
+    ++o_.auxiliary;
+    return o_.auxiliary_result;
+  }
+  Error transfer(bool, size_t, void*, size_t) noexcept override {
+    ++o_.transfers;
+    return Error::Ok;
+  }
+
+ private:
+  std::vector<std::shared_ptr<void>> imported_owners_;
+  Observations& o_;
+};
+
+class VgfPreparedExecutionTest : public ::testing::Test {
+ protected:
+  VgfPreparedExecution make() {
+    auto owner = std::shared_ptr<void>(new int(1), [this](void* p) {
+      o.destruction.push_back("method/backing");
+      delete static_cast<int*>(p);
+    });
+    return make_vgf_prepared_execution(
+        std::make_unique<FakePreparedDriver>(o), std::move(owner));
+  }
+  VgfPreparedSubmit request() {
+    VgfPreparedSubmit r;
+    r.expected_device = reinterpret_cast<VkDevice>(1);
+    r.expected_queue_family_index = 2;
+    return r;
+  }
+  VgfIOBindingSetRequest bindings() {
+    VgfIOBindingSetRequest r;
+    r.expected_device = reinterpret_cast<VkDevice>(1);
+    r.expected_queue_family_index = 2;
+    for (size_t i = 0; i < 3; ++i)
+      r.bindings.push_back(
+          {i == 0 ? SlotType::Input : SlotType::Output,
+           i == 0 ? 0 : i - 1,
+           ExternalIOTarget::Tensor,
+           {{1, 4, 4, 4},
+            VK_FORMAT_R8_SINT,
+            64,
+            VK_BUFFER_USAGE_STORAGE_BUFFER_BIT}});
+    return r;
+  }
+  VgfExternalIOBindingSetRequest external_bindings() {
+    auto b = bindings();
+    VgfExternalIOBindingSetRequest r;
+    r.expected_device = b.expected_device;
+    r.expected_queue_family_index = b.expected_queue_family_index;
+    for (size_t i = 0; i < b.bindings.size(); ++i) {
+      VgfApplicationAllocation a;
+      a.owner = std::make_shared<int>(i);
+      a.buffer = reinterpret_cast<VkBuffer>(i + 10);
+      a.memory = reinterpret_cast<VkDeviceMemory>(i + 10);
+      a.allocation_bytes = 256;
+      a.memory_offset = 64;
+      a.buffer_bytes = 64;
+      a.memory_type_index = 1;
+      a.usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT;
+      r.bindings.push_back({b.bindings[i], a});
+    }
+    return r;
+  }
+  Observations o;
+};
+
+TEST_F(
+    VgfPreparedExecutionTest,
+    ExternalBindingsRetainOwnersWithoutPreparedCycle) {
+  auto execution = make();
+  auto r = external_bindings();
+  auto device = execution.retain_device();
+  std::weak_ptr<void> weak = r.bindings[0].allocation.owner;
+  ASSERT_EQ(execution.bind_external_io(r), Error::Ok);
+  r.bindings.clear();
+  EXPECT_FALSE(weak.expired());
+  EXPECT_EQ(
+      execution.bind_external_io(external_bindings()), Error::InvalidState);
+  uint8_t byte = 0;
+  EXPECT_EQ(execution.write_input(0, &byte, 1), Error::NotSupported);
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  ASSERT_EQ(token->wait(0), VK_SUCCESS);
+  EXPECT_EQ(execution.read_output(0, &byte, 1), Error::NotSupported);
+  execution = {};
+  EXPECT_FALSE(weak.expired());
+  token->reset();
+  EXPECT_TRUE(weak.expired());
+  EXPECT_EQ(o.drivers_destroyed, 1);
+  EXPECT_EQ(device.use_count(), 1);
+}
+TEST_F(
+    VgfPreparedExecutionTest,
+    ExternalBindingRejectedAfterExportOrExecution) {
+  auto execution = make();
+  auto views = execution.acquire_io_bindings(bindings());
+  ASSERT_TRUE(views.ok());
+  EXPECT_EQ(
+      execution.bind_external_io(external_bindings()), Error::InvalidState);
+  auto other = make();
+  auto token = other.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  token->reset();
+  EXPECT_EQ(other.bind_external_io(external_bindings()), Error::InvalidState);
+  EXPECT_EQ(o.binds, 0);
+}
+TEST_F(
+    VgfPreparedExecutionTest,
+    ExternalBindingRejectsMalformedOwnerContextMetadata) {
+  auto execution = make();
+  auto r = external_bindings();
+  r.bindings[0].allocation.owner.reset();
+  EXPECT_EQ(execution.bind_external_io(r), Error::InvalidArgument);
+  r = external_bindings();
+  r.bindings[0].allocation.owner = execution.retain_context();
+  EXPECT_EQ(execution.bind_external_io(r), Error::InvalidArgument);
+  r = external_bindings();
+  r.expected_device = VK_NULL_HANDLE;
+  EXPECT_EQ(execution.bind_external_io(r), Error::InvalidArgument);
+  r = external_bindings();
+  r.bindings[0].binding.expected.format = VK_FORMAT_R8_UINT;
+  EXPECT_EQ(execution.bind_external_io(r), Error::InvalidArgument);
+  r = external_bindings();
+  r.bindings[0].allocation.memory_type_index = 32;
+  EXPECT_EQ(execution.bind_external_io(r), Error::InvalidArgument);
+  EXPECT_EQ(o.binds, 0);
+}
+TEST_F(
+    VgfPreparedExecutionTest,
+    ExternalBindingRejectsDuplicatesSharedMemoryAndUnsupportedAllocations) {
+  auto execution = make();
+  auto r = external_bindings();
+  r.bindings.push_back(r.bindings[0]);
+  EXPECT_EQ(execution.bind_external_io(r), Error::InvalidArgument);
+  r = external_bindings();
+  r.bindings[1].allocation.memory = r.bindings[0].allocation.memory;
+  EXPECT_EQ(execution.bind_external_io(r), Error::NotSupported);
+  r = external_bindings();
+  r.bindings[0].allocation.dedicated = true;
+  EXPECT_EQ(execution.bind_external_io(r), Error::NotSupported);
+  r = external_bindings();
+  r.bindings[0].allocation.imported_memory = true;
+  EXPECT_EQ(execution.bind_external_io(r), Error::NotSupported);
+  r = external_bindings();
+  r.bindings[0].allocation.export_handle_types = 1;
+  EXPECT_EQ(execution.bind_external_io(r), Error::NotSupported);
+  EXPECT_EQ(o.binds, 0);
+}
+TEST_F(VgfPreparedExecutionTest, ExternalBindingValidationFailureAllowsRetry) {
+  auto execution = make();
+  auto r = external_bindings();
+  r.bindings.pop_back();
+  EXPECT_EQ(execution.bind_external_io(r), Error::InvalidArgument);
+  EXPECT_EQ(execution.bind_external_io(external_bindings()), Error::Ok);
+}
+TEST_F(
+    VgfPreparedExecutionTest,
+    ExternalBindingPublicationFailureIsTerminalAndRetained) {
+  auto execution = make();
+  auto r = external_bindings();
+  std::weak_ptr<void> weak = r.bindings[0].allocation.owner;
+  o.bind_result = Error::Internal;
+  EXPECT_EQ(execution.bind_external_io(r), Error::Internal);
+  r.bindings.clear();
+  EXPECT_FALSE(weak.expired());
+  EXPECT_EQ(execution.enqueue(request()).error(), Error::InvalidState);
+  EXPECT_EQ(
+      execution.bind_external_io(external_bindings()), Error::InvalidState);
+  execution = {};
+  EXPECT_TRUE(weak.expired());
+}
+TEST(
+    VgfApplicationMemoryTest,
+    ValidatesAlignmentTypesCapacityAndNormalAllocationContract) {
+  VgfApplicationAllocation a;
+  a.allocation_bytes = 256;
+  a.memory_offset = 64;
+  a.buffer_bytes = 64;
+  a.memory_type_index = 1;
+  VkMemoryRequirements tensor{128, 64, 2}, buffer{64, 16, 2};
+  VkPhysicalDeviceMemoryProperties properties{};
+  properties.memoryTypeCount = 2;
+  properties.memoryTypes[1].propertyFlags = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT;
+  auto valid = [&] {
+    return detail::validate_application_memory(
+        a, tensor, buffer, properties, false);
+  };
+  EXPECT_EQ(valid(), Error::Ok);
+  a.memory_offset = 65;
+  EXPECT_EQ(valid(), Error::InvalidArgument);
+  a.memory_offset = 192;
+  EXPECT_EQ(valid(), Error::InvalidArgument);
+  a.memory_offset = UINT64_MAX;
+  EXPECT_EQ(valid(), Error::InvalidArgument);
+  a.memory_offset = 64;
+  a.memory_type_index = 32;
+  EXPECT_EQ(valid(), Error::InvalidArgument);
+  a.memory_type_index = 0;
+  EXPECT_EQ(valid(), Error::NotSupported);
+  a.memory_type_index = 1;
+  buffer.memoryTypeBits = 1;
+  EXPECT_EQ(valid(), Error::NotSupported);
+  buffer.memoryTypeBits = 2;
+  a.buffer_bytes = 65;
+  EXPECT_EQ(valid(), Error::InvalidArgument);
+  a.buffer_bytes = 64;
+  properties.memoryTypes[1].propertyFlags = VK_MEMORY_PROPERTY_PROTECTED_BIT;
+  EXPECT_EQ(valid(), Error::NotSupported);
+  properties.memoryTypes[1].propertyFlags = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT;
+  EXPECT_EQ(
+      detail::validate_application_memory(a, tensor, buffer, properties, true),
+      Error::NotSupported);
+  a.dedicated = true;
+  EXPECT_EQ(valid(), Error::NotSupported);
+}
+
+TEST_F(
+    VgfPreparedExecutionTest,
+    TypedBindingsPreserveSlotIdentityAndRequestedOrder) {
+  auto execution = make();
+  auto r = bindings();
+  std::swap(r.bindings[0], r.bindings[2]);
+  auto set = execution.acquire_io_bindings(r);
+  ASSERT_TRUE(set.ok());
+  ASSERT_EQ(set->bindings.size(), 3u);
+  EXPECT_EQ(set->bindings[0].slot, SlotType::Output);
+  EXPECT_EQ(set->bindings[0].index, 1u);
+  EXPECT_EQ(set->bindings[0].resource.buffer, reinterpret_cast<VkBuffer>(3));
+  EXPECT_EQ(set->bindings[2].slot, SlotType::Input);
+  EXPECT_EQ(set->context.device, r.expected_device);
+  auto legacy = execution.gpu_buffer(true, 0);
+  ASSERT_TRUE(legacy.ok());
+  EXPECT_EQ(legacy->buffer, set->bindings[2].resource.buffer);
+  EXPECT_EQ(o.submits, 0);
+}
+TEST_F(
+    VgfPreparedExecutionTest,
+    DescribesPhysicalLayoutWithoutExportingOrSubmitting) {
+  auto execution = make();
+  auto d = execution.describe_io(SlotType::Input, 0);
+  ASSERT_TRUE(d.ok());
+  EXPECT_EQ(d->shape, (std::vector<int64_t>{1, 4, 4, 4}));
+  EXPECT_EQ(d->format, VK_FORMAT_R8_SINT);
+  EXPECT_EQ(d->bytes, 64u);
+  EXPECT_EQ(o.exports, 0);
+  EXPECT_EQ(o.submits, 0);
+}
+TEST_F(VgfPreparedExecutionTest, RejectsDuplicateAndInvalidSlotsBeforeExport) {
+  auto execution = make();
+  auto r = bindings();
+  r.bindings.push_back(r.bindings[0]);
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  r = bindings();
+  r.bindings[1].index = 2;
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  r = bindings();
+  r.bindings[1].slot = static_cast<SlotType>(99);
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  EXPECT_EQ(
+      execution.describe_io(static_cast<SlotType>(99), 0).error(),
+      Error::InvalidArgument);
+  EXPECT_EQ(o.exports, 0);
+}
+TEST_F(VgfPreparedExecutionTest, UnsupportedTargetsDoNotSilentlyFallBack) {
+  auto execution = make();
+  auto r = bindings();
+  r.bindings[0].target = ExternalIOTarget::Staging;
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::NotSupported);
+  EXPECT_EQ(
+      execution.describe_io(SlotType::Input, 0, ExternalIOTarget::Staging)
+          .error(),
+      Error::NotSupported);
+  r.bindings[0].target = static_cast<ExternalIOTarget>(99);
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  const auto c = execution.io_capabilities();
+  EXPECT_TRUE(c.delegate_owned_tensor_buffers);
+  EXPECT_FALSE(
+      c.staging || c.application_owned_images || c.android_hardware_buffers);
+  EXPECT_EQ(o.exports, 0);
+}
+TEST_F(VgfPreparedExecutionTest, BindingSetRejectsContextMismatchAndEmptySet) {
+  auto execution = make();
+  auto r = bindings();
+  r.expected_device = reinterpret_cast<VkDevice>(9);
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  r = bindings();
+  r.expected_queue_family_index = 7;
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  r = bindings();
+  r.bindings.clear();
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  EXPECT_EQ(o.exports, 0);
+}
+TEST_F(VgfPreparedExecutionTest, ExactMetadataAndUsageCheckedBeforeAnyExport) {
+  auto execution = make();
+  auto r = bindings();
+  r.bindings.back().expected.shape = {1, 2, 8, 4};
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  r = bindings();
+  r.bindings.back().expected.format = VK_FORMAT_R8_UINT;
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  r = bindings();
+  ++r.bindings.back().expected.bytes;
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  r = bindings();
+  r.bindings.back().expected.usage = VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT;
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  r = bindings();
+  r.bindings.back().expected.usage = 0;
+  EXPECT_EQ(execution.acquire_io_bindings(r).error(), Error::InvalidArgument);
+  EXPECT_EQ(o.exports, 0);
+}
+TEST_F(VgfPreparedExecutionTest, OverlappingTensorResourcesRejected) {
+  auto execution = make();
+  o.alias_resources = true;
+  EXPECT_EQ(
+      execution.acquire_io_bindings(bindings()).error(), Error::NotSupported);
+  EXPECT_EQ(o.submits, 0);
+}
+TEST_F(VgfPreparedExecutionTest, ExportMetadataMustMatchDescription) {
+  auto execution = make();
+  o.invalid_export_format = true;
+  EXPECT_EQ(execution.acquire_io_bindings(bindings()).error(), Error::Internal);
+}
+TEST_F(
+    VgfPreparedExecutionTest,
+    PartialExportFailureDoesNotReturnPartialSetOrLeakOwner) {
+  auto execution = make();
+  o.export_failure_at = 1;
+  EXPECT_EQ(
+      execution.acquire_io_bindings(bindings()).error(), Error::NotSupported);
+  o.export_failure_at = -1;
+  {
+    auto retry = execution.acquire_io_bindings(bindings());
+    ASSERT_TRUE(retry.ok());
+  }
+  execution = {};
+  EXPECT_EQ(o.drivers_destroyed, 1);
+}
+TEST_F(
+    VgfPreparedExecutionTest,
+    BindingSetRetainsMethodUntilLastConsumerRelease) {
+  auto execution = make();
+  auto set = execution.acquire_io_bindings(bindings());
+  ASSERT_TRUE(set.ok());
+  auto r = request();
+  r.resources = set->bindings[0].resource.owner;
+  auto token = execution.enqueue(r);
+  ASSERT_TRUE(token.ok());
+  EXPECT_EQ(
+      execution.describe_io(SlotType::Input, 0).error(), Error::InvalidState);
+  EXPECT_EQ(
+      execution.acquire_io_bindings(bindings()).error(), Error::InvalidState);
+  ASSERT_EQ(token->wait(0), VK_SUCCESS);
+  EXPECT_EQ(
+      execution.acquire_io_bindings(bindings()).error(), Error::InvalidState);
+  token->reset();
+  r.resources.reset();
+  execution = {};
+  EXPECT_EQ(o.drivers_destroyed, 0);
+  auto retained = set->bindings[1].resource;
+  set->bindings.clear();
+  EXPECT_EQ(o.drivers_destroyed, 0);
+  retained.owner.reset();
+  EXPECT_EQ(o.drivers_destroyed, 1);
+}
+TEST_F(
+    VgfPreparedExecutionTest,
+    EmptyAndFailedExecutionsRejectBindingOperations) {
+  VgfPreparedExecution empty;
+  EXPECT_EQ(empty.describe_io(SlotType::Input, 0).error(), Error::InvalidState);
+  EXPECT_EQ(empty.acquire_io_bindings(bindings()).error(), Error::InvalidState);
+  auto execution = make();
+  o.submit_result = VK_ERROR_DEVICE_LOST;
+  EXPECT_FALSE(execution.enqueue(request()).ok());
+  EXPECT_EQ(
+      execution.describe_io(SlotType::Input, 0).error(), Error::InvalidState);
+  EXPECT_EQ(
+      execution.acquire_io_bindings(bindings()).error(), Error::InvalidState);
+}
+
+TEST_F(VgfPreparedExecutionTest, BufferViewPinsMethodAndRejectsPendingLookup) {
+  auto execution = make();
+  auto view = execution.gpu_buffer(true, 0);
+  ASSERT_TRUE(view.ok());
+  ASSERT_TRUE(view->owner);
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  EXPECT_EQ(execution.gpu_buffer(false, 0).error(), Error::InvalidState);
+  token->reset();
+  execution = {};
+  EXPECT_EQ(o.drivers_destroyed, 0);
+  view->owner.reset();
+  EXPECT_EQ(o.drivers_destroyed, 1);
+}
+TEST_F(VgfPreparedExecutionTest, AuxiliaryCommandsCannotRacePendingGraph) {
+  auto execution = make();
+  auto command = reinterpret_cast<VkCommandBuffer>(3);
+  EXPECT_EQ(execution.execute_commands(VK_NULL_HANDLE), Error::InvalidArgument);
+  EXPECT_EQ(execution.execute_commands(command), Error::Ok);
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  EXPECT_EQ(execution.execute_commands(command), Error::InvalidState);
+  EXPECT_EQ(o.auxiliary, 1);
+  token->reset();
+  o.auxiliary_result = Error::Internal;
+  EXPECT_EQ(execution.execute_commands(command), Error::Internal);
+  EXPECT_EQ(execution.enqueue(request()).error(), Error::InvalidState);
+}
+
+TEST_F(
+    VgfPreparedExecutionTest,
+    TimeoutPreservesResourcesAndAllowsLaterCompletion) {
+  auto execution = make();
+  auto r = request();
+  auto owner = std::make_shared<int>(7);
+  std::weak_ptr<void> weak = owner;
+  r.producer = reinterpret_cast<VkCommandBuffer>(3);
+  r.resources = owner;
+  auto token = execution.enqueue(r);
+  ASSERT_TRUE(token.ok());
+  owner.reset();
+  r.resources.reset();
+  o.wait_result = VK_TIMEOUT;
+  EXPECT_EQ(token->wait(0), VK_TIMEOUT);
+  EXPECT_FALSE(weak.expired());
+  EXPECT_EQ(o.drains, 0);
+  EXPECT_EQ(execution.enqueue(request()).error(), Error::InvalidState);
+  EXPECT_EQ(
+      execution.acquire_io_bindings(bindings()).error(), Error::InvalidState);
+  o.wait_result = VK_SUCCESS;
+  EXPECT_EQ(token->wait(1000), VK_SUCCESS);
+  EXPECT_FALSE(weak.expired());
+  token->reset();
+  EXPECT_TRUE(weak.expired());
+  EXPECT_TRUE(execution.enqueue(request()).ok());
+}
+
+TEST_F(VgfPreparedExecutionTest, PreboundLoadDisablesRebindingAndHostCopies) {
+  o.prebound = true;
+  auto execution = make();
+  uint8_t input[64]{};
+  EXPECT_EQ(
+      execution.bind_external_io(external_bindings()), Error::InvalidState);
+  EXPECT_EQ(
+      execution.write_input(0, input, sizeof(input)), Error::NotSupported);
+  auto views = execution.acquire_io_bindings(bindings());
+  ASSERT_TRUE(views.ok());
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  EXPECT_EQ(token->wait(1000), VK_SUCCESS);
+  EXPECT_EQ(
+      execution.read_output(0, input, sizeof(input)), Error::NotSupported);
+  EXPECT_EQ(o.transfers, 0);
+  EXPECT_EQ(o.binds, 0);
+}
+
+TEST_F(VgfPreparedExecutionTest, ConcurrentEnqueueHasOneOutstandingToken) {
+  auto execution = make();
+  std::promise<void> start;
+  auto ready = start.get_future().share();
+  auto first = std::async(std::launch::async, [&] {
+    ready.wait();
+    return execution.enqueue(request());
+  });
+  auto second = std::async(std::launch::async, [&] {
+    ready.wait();
+    return execution.enqueue(request());
+  });
+  start.set_value();
+  auto a = first.get();
+  auto b = second.get();
+  EXPECT_NE(a.ok(), b.ok());
+  EXPECT_EQ(o.submits, 1);
+  EXPECT_EQ(a.ok() ? b.error() : a.error(), Error::InvalidState);
+}
+
+TEST_F(
+    VgfPreparedExecutionTest,
+    InvalidSubmissionDoesNotFreezeBindingsOrPoisonGraph) {
+  auto execution = make();
+  auto bad = request();
+  bad.expected_queue_family_index = 99;
+  EXPECT_EQ(execution.enqueue(bad).error(), Error::InvalidArgument);
+  EXPECT_EQ(o.submits, 0);
+  EXPECT_EQ(execution.bind_external_io(external_bindings()), Error::Ok);
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  EXPECT_EQ(token->wait(1000), VK_SUCCESS);
+}
+
+TEST_F(VgfPreparedExecutionTest, EnqueueReturnsBeforeCompletion) {
+  auto execution = make();
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  EXPECT_EQ(o.submits, 1);
+  EXPECT_EQ(o.waits, 0);
+  EXPECT_EQ(token->poll(), VK_NOT_READY);
+  o.wait_result = VK_TIMEOUT;
+  EXPECT_EQ(token->wait(42), VK_TIMEOUT);
+  EXPECT_EQ(o.timeout, 42u);
+  EXPECT_EQ(execution.enqueue(request()).error(), Error::InvalidState);
+  o.wait_result = VK_SUCCESS;
+  EXPECT_EQ(token->wait(123), VK_SUCCESS);
+}
+
+TEST_F(
+    VgfPreparedExecutionTest,
+    CompletionRetainsMethodAfterPreparedObjectRelease) {
+  auto execution = make();
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  execution = {};
+  EXPECT_EQ(o.drivers_destroyed, 0);
+  EXPECT_TRUE(o.destruction.empty());
+  token->reset();
+  EXPECT_EQ(o.waits, 1);
+  ASSERT_GE(o.destruction.size(), 3u);
+  EXPECT_EQ(o.destruction[o.destruction.size() - 2], "driver");
+  EXPECT_EQ(o.destruction.back(), "method/backing");
+}
+
+TEST_F(VgfPreparedExecutionTest, CompletedTokenMustBeReleasedBeforeReuse) {
+  auto execution = make();
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  ASSERT_EQ(token->wait(0), VK_SUCCESS);
+  EXPECT_EQ(execution.enqueue(request()).error(), Error::InvalidState);
+  token->reset();
+  EXPECT_EQ(token->poll(), VK_ERROR_INITIALIZATION_FAILED);
+  auto next = execution.enqueue(request());
+  ASSERT_TRUE(next.ok());
+  EXPECT_EQ(token->wait(0), VK_ERROR_INITIALIZATION_FAILED);
+  EXPECT_EQ(o.submits, 2);
+}
+
+TEST_F(VgfPreparedExecutionTest, MoveTransfersCompletionOwnership) {
+  auto execution = make();
+  auto result = execution.enqueue(request());
+  ASSERT_TRUE(result.ok());
+  VgfCompletion token = std::move(result.get());
+  EXPECT_EQ(result->poll(), VK_ERROR_INITIALIZATION_FAILED);
+  auto* same_token = &token;
+  token = std::move(*same_token);
+  EXPECT_EQ(token.wait(0), VK_SUCCESS);
+  token.reset();
+  EXPECT_EQ(o.waits, 1);
+}
+
+TEST_F(VgfPreparedExecutionTest, RejectsCpuAccessBeforeCompletion) {
+  auto execution = make();
+  uint8_t data = 0;
+  EXPECT_EQ(execution.read_output(0, &data, 1), Error::InvalidState);
+  EXPECT_EQ(execution.write_input(0, &data, 1), Error::Ok);
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  EXPECT_EQ(execution.write_input(0, &data, 1), Error::InvalidState);
+  EXPECT_EQ(execution.read_output(0, &data, 1), Error::InvalidState);
+  ASSERT_EQ(token->wait(0), VK_SUCCESS);
+  EXPECT_EQ(execution.read_output(0, &data, 1), Error::Ok);
+  EXPECT_EQ(o.transfers, 2);
+}
+
+TEST_F(
+    VgfPreparedExecutionTest,
+    RejectsContextMismatchAndUnownedExternalObjects) {
+  auto execution = make();
+  auto r = request();
+  r.expected_queue_family_index = 9;
+  EXPECT_EQ(execution.enqueue(r).error(), Error::InvalidArgument);
+  r = request();
+  r.expected_device = VK_NULL_HANDLE;
+  EXPECT_EQ(execution.enqueue(r).error(), Error::InvalidArgument);
+  r = request();
+  r.producer = reinterpret_cast<VkCommandBuffer>(3);
+  EXPECT_EQ(execution.enqueue(r).error(), Error::InvalidArgument);
+  r.resources = std::make_shared<int>(1);
+  r.waits.push_back({VK_NULL_HANDLE, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT});
+  EXPECT_EQ(execution.enqueue(r).error(), Error::InvalidArgument);
+  EXPECT_EQ(o.submits, 0);
+}
+
+TEST_F(VgfPreparedExecutionTest, RetainsFrameResourcesThroughCompletion) {
+  auto execution = make();
+  auto r = request();
+  r.producer = reinterpret_cast<VkCommandBuffer>(3);
+  r.resources = std::make_shared<int>(5);
+  std::weak_ptr<void> weak = r.resources;
+  auto token = execution.enqueue(r);
+  ASSERT_TRUE(token.ok());
+  r.resources.reset();
+  execution = {};
+  EXPECT_FALSE(weak.expired());
+  ASSERT_EQ(token->wait(0), VK_SUCCESS);
+  token->reset();
+  EXPECT_TRUE(weak.expired());
+}
+
+TEST_F(VgfPreparedExecutionTest, SubmitFailureDrainsBeforeFrameOwnerRelease) {
+  auto execution = make();
+  auto r = request();
+  r.producer = reinterpret_cast<VkCommandBuffer>(3);
+  r.resources = std::shared_ptr<void>(new int(1), [this](void* p) {
+    EXPECT_GT(o.drains, 0);
+    delete static_cast<int*>(p);
+  });
+  o.submit_result = VK_ERROR_DEVICE_LOST;
+  EXPECT_EQ(execution.enqueue(r).error(), Error::Internal);
+  r.resources.reset();
+  EXPECT_EQ(o.waits, 0);
+  EXPECT_EQ(o.drains, 1);
+  EXPECT_EQ(execution.enqueue(request()).error(), Error::InvalidState);
+}
+
+TEST_F(VgfPreparedExecutionTest, FailedWaitDrainsOnReleaseAndPreventsReuse) {
+  auto execution = make();
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  o.wait_result = VK_ERROR_DEVICE_LOST;
+  EXPECT_EQ(token->wait(0), VK_ERROR_DEVICE_LOST);
+  EXPECT_EQ(token->poll(), VK_ERROR_DEVICE_LOST);
+  token->reset();
+  EXPECT_EQ(o.drains, 1);
+  EXPECT_EQ(execution.enqueue(request()).error(), Error::InvalidState);
+}
+
+TEST_F(VgfPreparedExecutionTest, DestructorTimeoutFallsBackToDrain) {
+  auto execution = make();
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  o.wait_result = VK_TIMEOUT;
+  token->reset();
+  EXPECT_EQ(o.timeout, std::numeric_limits<uint64_t>::max());
+  EXPECT_EQ(o.drains, 1);
+  EXPECT_EQ(execution.enqueue(request()).error(), Error::InvalidState);
+}
+
+TEST_F(VgfPreparedExecutionTest, ContextLeaseKeepsDeviceOwnerAlive) {
+  auto execution = make();
+  auto context_owner = execution.retain_context();
+  execution = {};
+  EXPECT_EQ(o.drivers_destroyed, 0);
+  context_owner.reset();
+  EXPECT_EQ(o.drivers_destroyed, 1);
+  EXPECT_EQ(o.destruction.back(), "method/backing");
+}
+
+TEST_F(VgfPreparedExecutionTest, FrameOwnerMayRetainContextWithoutLeaking) {
+  auto execution = make();
+  auto context_owner = execution.retain_context();
+  std::weak_ptr<void> weak = context_owner;
+  auto r = request();
+  r.resources = context_owner;
+  auto token = execution.enqueue(r);
+  ASSERT_TRUE(token.ok());
+  r.resources.reset();
+  context_owner.reset();
+  execution = {};
+  EXPECT_FALSE(weak.expired());
+  token->reset();
+  EXPECT_TRUE(weak.expired());
+}
+
+TEST_F(VgfPreparedExecutionTest, MoveAssignmentDrainsThePreviousToken) {
+  auto first = make();
+  auto second = make();
+  auto a = first.enqueue(request());
+  auto b = second.enqueue(request());
+  ASSERT_TRUE(a.ok());
+  ASSERT_TRUE(b.ok());
+  a.get() = std::move(b.get());
+  EXPECT_EQ(o.waits, 1);
+  EXPECT_EQ(b->poll(), VK_ERROR_INITIALIZATION_FAILED);
+  a->reset();
+  EXPECT_EQ(o.waits, 2);
+}
+
+TEST_F(VgfPreparedExecutionTest, PollErrorRetainsOwnerUntilDrain) {
+  auto execution = make();
+  auto token = execution.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  execution = {};
+  o.poll_result = VK_ERROR_DEVICE_LOST;
+  EXPECT_EQ(token->poll(), VK_ERROR_DEVICE_LOST);
+  EXPECT_EQ(o.drivers_destroyed, 0);
+  token->reset();
+  EXPECT_GT(o.drains, 0);
+  EXPECT_EQ(o.drivers_destroyed, 1);
+}
+
+TEST_F(VgfPreparedExecutionTest, WaitingOnOnePreparedGraphDoesNotBlockAnother) {
+  auto first = make();
+  auto second = make();
+  auto token = first.enqueue(request());
+  ASSERT_TRUE(token.ok());
+  std::promise<void> entered, release;
+  auto entered_future = entered.get_future();
+  auto released = release.get_future().share();
+  o.on_wait = [&] {
+    entered.set_value();
+    released.wait();
+  };
+  std::thread waiter([&] { EXPECT_EQ(token->wait(UINT64_MAX), VK_SUCCESS); });
+  EXPECT_EQ(
+      entered_future.wait_for(std::chrono::seconds(2)),
+      std::future_status::ready);
+  auto independent = second.enqueue(request());
+  EXPECT_TRUE(independent.ok());
+  release.set_value();
+  waiter.join();
+  o.on_wait = {};
+}
+
+TEST_F(VgfPreparedExecutionTest, DuplicateSemaphoreWaitRejectedBeforeSubmit) {
+  auto execution = make();
+  auto r = request();
+  r.resources = std::make_shared<int>(1);
+  const auto semaphore = reinterpret_cast<VkSemaphore>(3);
+  r.waits = {
+      {semaphore, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT},
+      {semaphore, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT}};
+  EXPECT_EQ(execution.enqueue(r).error(), Error::InvalidArgument);
+  EXPECT_EQ(o.submits, 0);
+  r.waits.resize(1);
+  EXPECT_TRUE(execution.enqueue(r).ok());
+}
+TEST_F(VgfPreparedExecutionTest, DuplicateSemaphoreSignalRejectedBeforeSubmit) {
+  auto execution = make();
+  auto r = request();
+  r.resources = std::make_shared<int>(1);
+  const auto semaphore = reinterpret_cast<VkSemaphore>(3);
+  r.signals = {semaphore, semaphore};
+  EXPECT_EQ(execution.enqueue(r).error(), Error::InvalidArgument);
+  EXPECT_EQ(o.submits, 0);
+  r.signals.resize(1);
+  EXPECT_TRUE(execution.enqueue(r).ok());
+}
+
+TEST_F(VgfPreparedExecutionTest, ForwardsOwnedGpuDependenciesWithoutHostWait) {
+  auto execution = make();
+  auto r = request();
+  r.resources = std::make_shared<int>(1);
+  r.waits.push_back(
+      {reinterpret_cast<VkSemaphore>(3), VK_PIPELINE_STAGE_ALL_COMMANDS_BIT});
+  r.signals.push_back(reinterpret_cast<VkSemaphore>(4));
+  auto token = execution.enqueue(r);
+  ASSERT_TRUE(token.ok());
+  EXPECT_EQ(o.wait_count, 1u);
+  EXPECT_EQ(o.signal_count, 1u);
+  EXPECT_EQ(o.waits, 0);
+}
+
+namespace fb = executorch_flatbuffer;
+std::vector<uint8_t>
+plan(bool dynamic, bool mixed, bool reorder, bool wrong_backend) {
+  flatbuffers::FlatBufferBuilder b;
+  const auto sizes = b.CreateVector(std::vector<int32_t>{1});
+  const auto order = b.CreateVector(std::vector<uint8_t>{0});
+  fb::TensorBuilder tensor_builder(b);
+  tensor_builder.add_sizes(sizes);
+  tensor_builder.add_dim_order(order);
+  tensor_builder.add_shape_dynamism(
+      dynamic ? fb::TensorShapeDynamism::DYNAMIC_BOUND
+              : fb::TensorShapeDynamism::STATIC);
+  const auto tensor = tensor_builder.Finish();
+  const auto value =
+      fb::CreateEValue(b, fb::KernelTypes::Tensor, tensor.Union());
+  const auto values = b.CreateVector(
+      std::vector<flatbuffers::Offset<fb::EValue>>{value, value});
+  const auto inputs = b.CreateVector(std::vector<int32_t>{0});
+  const auto outputs = b.CreateVector(std::vector<int32_t>{1});
+  const auto args = b.CreateVector(
+      reorder ? std::vector<int32_t>{1, 0} : std::vector<int32_t>{0, 1});
+  const auto call = fb::CreateDelegateCall(b, 0, args);
+  const auto instruction = fb::CreateInstruction(
+      b, fb::InstructionArguments::DelegateCall, call.Union());
+  std::vector<flatbuffers::Offset<fb::Instruction>> instructions{instruction};
+  if (mixed)
+    instructions.push_back(instruction);
+  const auto instruction_vector = b.CreateVector(instructions);
+  const auto chain = fb::CreateChain(b, inputs, outputs, instruction_vector);
+  const auto chains =
+      b.CreateVector(std::vector<flatbuffers::Offset<fb::Chain>>{chain});
+  const auto delegate = fb::CreateBackendDelegate(
+      b, b.CreateString(wrong_backend ? "OtherBackend" : "VgfBackend"));
+  const auto delegates = b.CreateVector(
+      std::vector<flatbuffers::Offset<fb::BackendDelegate>>{delegate});
+  const auto name = b.CreateString("forward");
+  const auto memory = b.CreateVector(std::vector<int64_t>{0});
+  fb::ExecutionPlanBuilder builder(b);
+  builder.add_name(name);
+  builder.add_values(values);
+  builder.add_inputs(inputs);
+  builder.add_outputs(outputs);
+  builder.add_chains(chains);
+  builder.add_delegates(delegates);
+  builder.add_non_const_buffer_sizes(memory);
+  b.Finish(builder.Finish());
+  return {b.GetBufferPointer(), b.GetBufferPointer() + b.GetSize()};
+}
+
+TEST(
+    VgfPreparedEligibilityTest,
+    AcceptsOnlyDirectStaticIdentityMappedDelegate) {
+  for (int variant = 0; variant < 5; ++variant) {
+    auto bytes = plan(variant == 1, variant == 2, variant == 3, variant == 4);
+    auto meta = executorch::runtime::MethodMeta::from_serialized_execution_plan(
+        bytes.data(), bytes.size());
+    ASSERT_TRUE(meta.ok()) << variant;
+    EXPECT_EQ(meta->is_direct_static_delegate("VgfBackend"), variant == 0)
+        << variant;
+    EXPECT_FALSE(meta->is_direct_static_delegate(nullptr));
+  }
+}
+} // namespace
+} // namespace executorch::backends::vgf
diff --git a/backends/arm/test/vgf_submission_test.cpp b/backends/arm/test/vgf_submission_test.cpp
new file mode 100644
index 0000000..4429899
--- /dev/null
+++ b/backends/arm/test/vgf_submission_test.cpp
@@ -0,0 +1,308 @@
+/*
+ * Copyright 2026 Arm Limited and/or its affiliates.
+ *
+ * This source code is licensed under the BSD-style license found in the
+ * LICENSE file in the root directory of this source tree.
+ */
+#include <executorch/backends/arm/runtime/VGFSubmission.h>
+
+#include <gtest/gtest.h>
+
+#include <limits>
+#include <type_traits>
+#include <vector>
+
+namespace executorch::backends::vgf {
+namespace {
+
+template <typename T>
+T handle(uintptr_t value) {
+  if constexpr (std::is_pointer_v<T>) {
+    return reinterpret_cast<T>(value);
+  } else {
+    return static_cast<T>(value);
+  }
+}
+
+struct FakeVulkan {
+  VkResult reset_result = VK_SUCCESS;
+  VkResult submit_result = VK_SUCCESS;
+  VkResult wait_result = VK_SUCCESS;
+  VkResult poll_result = VK_NOT_READY;
+  int reset_calls = 0;
+  int submit_calls = 0;
+  int wait_calls = 0;
+  int poll_calls = 0;
+  uint64_t timeout = 0;
+  VkDevice device = VK_NULL_HANDLE;
+  VkQueue queue = VK_NULL_HANDLE;
+  VkFence fence = VK_NULL_HANDLE;
+  std::vector<VkCommandBuffer> commands;
+  VkSemaphore wait_semaphore = VK_NULL_HANDLE;
+  VkPipelineStageFlags wait_stage = 0;
+  VkSemaphore signal_semaphore = VK_NULL_HANDLE;
+  const void* next = nullptr;
+};
+
+FakeVulkan* active = nullptr;
+
+VKAPI_ATTR VkResult VKAPI_CALL
+reset_fences(VkDevice device, uint32_t count, const VkFence* fences) {
+  EXPECT_EQ(count, 1u);
+  active->device = device;
+  active->fence = fences[0];
+  ++active->reset_calls;
+  return active->reset_result;
+}
+
+VKAPI_ATTR VkResult VKAPI_CALL queue_submit(
+    VkQueue queue,
+    uint32_t count,
+    const VkSubmitInfo* info,
+    VkFence fence) {
+  EXPECT_EQ(count, 1u);
+  EXPECT_EQ(fence, active->fence);
+  active->queue = queue;
+  ++active->submit_calls;
+  active->commands.assign(
+      info->pCommandBuffers, info->pCommandBuffers + info->commandBufferCount);
+  if (info->waitSemaphoreCount) {
+    active->wait_semaphore = info->pWaitSemaphores[0];
+    active->wait_stage = info->pWaitDstStageMask[0];
+  }
+  if (info->signalSemaphoreCount) {
+    active->signal_semaphore = info->pSignalSemaphores[0];
+  }
+  active->next = info->pNext;
+  return active->submit_result;
+}
+
+VKAPI_ATTR VkResult VKAPI_CALL wait_for_fences(
+    VkDevice device,
+    uint32_t count,
+    const VkFence* fences,
+    VkBool32 wait_all,
+    uint64_t timeout) {
+  EXPECT_EQ(device, active->device);
+  EXPECT_EQ(count, 1u);
+  EXPECT_EQ(fences[0], active->fence);
+  EXPECT_EQ(wait_all, VK_TRUE);
+  ++active->wait_calls;
+  active->timeout = timeout;
+  return active->wait_result;
+}
+
+VKAPI_ATTR VkResult VKAPI_CALL
+get_fence_status(VkDevice device, VkFence fence) {
+  EXPECT_EQ(device, active->device);
+  EXPECT_EQ(fence, active->fence);
+  ++active->poll_calls;
+  return active->poll_result;
+}
+
+class VgfSubmissionTest : public ::testing::Test {
+ protected:
+  void SetUp() override {
+    active = &fake;
+    info.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO;
+    info.commandBufferCount = 1;
+    info.pCommandBuffers = &command;
+  }
+
+  void TearDown() override {
+    active = nullptr;
+  }
+
+  VkResult submit() {
+    return submission.submit(device, queue, fence, info, functions);
+  }
+
+  FakeVulkan fake;
+  VgfSubmission submission;
+  VkDevice device = handle<VkDevice>(1);
+  VkQueue queue = handle<VkQueue>(2);
+  VkFence fence = handle<VkFence>(3);
+  VkCommandBuffer command = handle<VkCommandBuffer>(4);
+  VkSubmitInfo info{};
+  VgfSubmissionFunctions functions{
+      reset_fences,
+      queue_submit,
+      wait_for_fences,
+      get_fence_status};
+};
+
+TEST_F(VgfSubmissionTest, SubmitDoesNotWaitOrPoll) {
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  EXPECT_TRUE(submission.pending());
+  EXPECT_EQ(fake.reset_calls, 1);
+  EXPECT_EQ(fake.submit_calls, 1);
+  EXPECT_EQ(fake.wait_calls, 0);
+  EXPECT_EQ(fake.poll_calls, 0);
+  EXPECT_EQ(fake.queue, queue);
+  EXPECT_EQ(fake.commands, std::vector<VkCommandBuffer>{command});
+}
+
+TEST_F(VgfSubmissionTest, CompletionBeforeSubmissionIsRejected) {
+  EXPECT_EQ(submission.poll(), VK_ERROR_INITIALIZATION_FAILED);
+  EXPECT_EQ(submission.wait(0), VK_ERROR_INITIALIZATION_FAILED);
+  EXPECT_EQ(fake.poll_calls, 0);
+  EXPECT_EQ(fake.wait_calls, 0);
+}
+
+TEST_F(VgfSubmissionTest, RejectsMissingHandlesAndDispatch) {
+  for (int i = 0; i < 7; ++i) {
+    auto f = functions;
+    if (i == 3)
+      f.reset_fences = nullptr;
+    if (i == 4)
+      f.queue_submit = nullptr;
+    if (i == 5)
+      f.wait_for_fences = nullptr;
+    if (i == 6)
+      f.get_fence_status = nullptr;
+    EXPECT_EQ(
+        submission.submit(
+            i == 0 ? VK_NULL_HANDLE : device,
+            i == 1 ? VK_NULL_HANDLE : queue,
+            i == 2 ? VK_NULL_HANDLE : fence,
+            info,
+            f),
+        VK_ERROR_INITIALIZATION_FAILED);
+  }
+  EXPECT_EQ(fake.reset_calls, 0);
+  EXPECT_EQ(fake.submit_calls, 0);
+}
+
+TEST_F(VgfSubmissionTest, CannotResetFenceWhilePending) {
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  EXPECT_EQ(submit(), VK_ERROR_INITIALIZATION_FAILED);
+  EXPECT_EQ(fake.reset_calls, 1);
+  EXPECT_EQ(fake.submit_calls, 1);
+  EXPECT_TRUE(submission.pending());
+}
+
+TEST_F(VgfSubmissionTest, PollRetainsPendingUntilCompletion) {
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  EXPECT_EQ(submission.poll(), VK_NOT_READY);
+  EXPECT_TRUE(submission.pending());
+  fake.poll_result = VK_SUCCESS;
+  EXPECT_EQ(submission.poll(), VK_SUCCESS);
+  EXPECT_FALSE(submission.pending());
+  EXPECT_EQ(submission.poll(), VK_SUCCESS);
+  EXPECT_EQ(submission.wait(0), VK_SUCCESS);
+  EXPECT_EQ(fake.poll_calls, 2);
+  EXPECT_EQ(fake.wait_calls, 0);
+}
+
+TEST_F(VgfSubmissionTest, WaitTimeoutRetainsResourcesAndCanBeRetried) {
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  fake.wait_result = VK_TIMEOUT;
+  EXPECT_EQ(submission.wait(123), VK_TIMEOUT);
+  EXPECT_EQ(fake.timeout, 123u);
+  EXPECT_TRUE(submission.pending());
+  EXPECT_EQ(submit(), VK_ERROR_INITIALIZATION_FAILED);
+  fake.wait_result = VK_SUCCESS;
+  EXPECT_EQ(submission.wait(456), VK_SUCCESS);
+  EXPECT_FALSE(submission.pending());
+  EXPECT_EQ(fake.timeout, 456u);
+}
+
+TEST_F(VgfSubmissionTest, SynchronousCallerStillWaitsToCompletion) {
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  ASSERT_EQ(submission.wait(std::numeric_limits<uint64_t>::max()), VK_SUCCESS);
+  EXPECT_EQ(fake.wait_calls, 1);
+  EXPECT_EQ(fake.timeout, std::numeric_limits<uint64_t>::max());
+  EXPECT_FALSE(submission.pending());
+}
+
+TEST_F(VgfSubmissionTest, CompletedSubmissionCanBeReused) {
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  ASSERT_EQ(submission.wait(0), VK_SUCCESS);
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  EXPECT_EQ(fake.reset_calls, 2);
+  EXPECT_TRUE(submission.pending());
+}
+
+TEST_F(VgfSubmissionTest, ResetFailureDoesNotSubmitOrWait) {
+  fake.reset_result = VK_ERROR_DEVICE_LOST;
+  EXPECT_EQ(submit(), VK_ERROR_DEVICE_LOST);
+  EXPECT_FALSE(submission.pending());
+  EXPECT_EQ(submission.wait(0), VK_ERROR_DEVICE_LOST);
+  EXPECT_EQ(submit(), VK_ERROR_INITIALIZATION_FAILED);
+  EXPECT_EQ(fake.reset_calls, 1);
+  EXPECT_EQ(fake.submit_calls, 0);
+  EXPECT_EQ(fake.wait_calls, 0);
+}
+
+TEST_F(VgfSubmissionTest, SubmitFailureDoesNotWaitOnUnsubmittedFence) {
+  fake.submit_result = VK_ERROR_OUT_OF_DEVICE_MEMORY;
+  EXPECT_EQ(submit(), VK_ERROR_OUT_OF_DEVICE_MEMORY);
+  EXPECT_FALSE(submission.pending());
+  EXPECT_EQ(submission.poll(), VK_ERROR_OUT_OF_DEVICE_MEMORY);
+  EXPECT_EQ(submission.wait(0), VK_ERROR_OUT_OF_DEVICE_MEMORY);
+  EXPECT_EQ(fake.wait_calls, 0);
+  EXPECT_EQ(fake.poll_calls, 0);
+}
+
+TEST_F(VgfSubmissionTest, FailedCompletionDoesNotReleasePendingResources) {
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  fake.wait_result = VK_ERROR_DEVICE_LOST;
+  EXPECT_EQ(submission.wait(0), VK_ERROR_DEVICE_LOST);
+  EXPECT_TRUE(submission.pending());
+  EXPECT_EQ(submission.poll(), VK_ERROR_DEVICE_LOST);
+  EXPECT_EQ(submit(), VK_ERROR_INITIALIZATION_FAILED);
+  EXPECT_EQ(fake.poll_calls, 0);
+  EXPECT_EQ(fake.reset_calls, 1);
+}
+
+TEST_F(VgfSubmissionTest, PollErrorIsTerminalUntilOwnerCleanup) {
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  fake.poll_result = VK_ERROR_OUT_OF_HOST_MEMORY;
+  EXPECT_EQ(submission.poll(), VK_ERROR_OUT_OF_HOST_MEMORY);
+  EXPECT_TRUE(submission.pending());
+  EXPECT_EQ(submission.wait(0), VK_ERROR_OUT_OF_HOST_MEMORY);
+  EXPECT_EQ(fake.wait_calls, 0);
+  // Simulate the owner having established quiescence, not cancellation.
+  submission.reset_after_quiescence();
+  EXPECT_FALSE(submission.pending());
+  EXPECT_EQ(submission.poll(), VK_ERROR_INITIALIZATION_FAILED);
+  EXPECT_EQ(submit(), VK_SUCCESS);
+}
+
+TEST_F(VgfSubmissionTest, PreservesFusedCommandsAndGpuDependencies) {
+  VkCommandBuffer commands[]{
+      handle<VkCommandBuffer>(10), command, handle<VkCommandBuffer>(11)};
+  VkSemaphore input_ready = handle<VkSemaphore>(12);
+  VkSemaphore output_ready = handle<VkSemaphore>(13);
+  VkPipelineStageFlags stage = VK_PIPELINE_STAGE_ALL_COMMANDS_BIT;
+  const uint64_t wait_value = 7;
+  const uint64_t signal_value = 8;
+  VkTimelineSemaphoreSubmitInfo timeline{};
+  timeline.sType = VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO;
+  timeline.waitSemaphoreValueCount = 1;
+  timeline.pWaitSemaphoreValues = &wait_value;
+  timeline.signalSemaphoreValueCount = 1;
+  timeline.pSignalSemaphoreValues = &signal_value;
+  info.pNext = &timeline;
+  info.commandBufferCount = 3;
+  info.pCommandBuffers = commands;
+  info.waitSemaphoreCount = 1;
+  info.pWaitSemaphores = &input_ready;
+  info.pWaitDstStageMask = &stage;
+  info.signalSemaphoreCount = 1;
+  info.pSignalSemaphores = &output_ready;
+  ASSERT_EQ(submit(), VK_SUCCESS);
+  EXPECT_EQ(
+      fake.commands, std::vector<VkCommandBuffer>(commands, commands + 3));
+  EXPECT_EQ(fake.wait_semaphore, input_ready);
+  EXPECT_EQ(fake.signal_semaphore, output_ready);
+  EXPECT_EQ(fake.wait_stage, stage);
+  EXPECT_EQ(fake.next, &timeline);
+  EXPECT_EQ(fake.wait_calls, 0);
+}
+
+static_assert(!std::is_copy_constructible_v<VgfSubmission>);
+static_assert(!std::is_move_constructible_v<VgfSubmission>);
+
+} // namespace
+} // namespace executorch::backends::vgf
diff --git a/examples/arm/vgf_async/CMakeLists.txt b/examples/arm/vgf_async/CMakeLists.txt
new file mode 100644
index 0000000..7a9b8f5
--- /dev/null
+++ b/examples/arm/vgf_async/CMakeLists.txt
@@ -0,0 +1,40 @@
+cmake_minimum_required(VERSION 3.24)
+project(vgf_async_example LANGUAGES C CXX)
+get_filename_component(EXECUTORCH_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../.." ABSOLUTE)
+option(VGF_ASYNC_INSPECT_ONLY "Build host metadata inspection only" OFF)
+set(EXECUTORCH_BUILD_EXTENSION_DATA_LOADER ON CACHE BOOL "")
+set(EXECUTORCH_BUILD_XNNPACK OFF CACHE BOOL "")
+set(EXECUTORCH_BUILD_EXECUTOR_RUNNER OFF CACHE BOOL "")
+if(NOT VGF_ASYNC_INSPECT_ONLY)
+  set(EXECUTORCH_BUILD_VGF ON CACHE BOOL "")
+  set(EXECUTORCH_BUILD_VULKAN ON CACHE BOOL "")
+  set(EXECUTORCH_BUILD_EXTENSION_TENSOR ON CACHE BOOL "")
+endif()
+if(NOT TARGET executorch)
+  add_subdirectory("${EXECUTORCH_ROOT}" executorch)
+endif()
+add_executable(vgf_async_smoke runner.cpp)
+target_compile_features(vgf_async_smoke PRIVATE cxx_std_17)
+target_compile_options(vgf_async_smoke PRIVATE -fexceptions)
+target_include_directories(vgf_async_smoke PRIVATE
+  "${EXECUTORCH_ROOT}/.." "${EXECUTORCH_ROOT}/runtime/core/portable_type/c10"
+  "${EXECUTORCH_ROOT}/backends/vulkan/third-party/Vulkan-Headers/include")
+target_link_libraries(vgf_async_smoke PRIVATE executorch extension_data_loader)
+if(VGF_ASYNC_INSPECT_ONLY)
+  target_compile_definitions(vgf_async_smoke PRIVATE VGF_ASYNC_INSPECT_ONLY=1)
+else()
+  target_link_libraries(vgf_async_smoke PRIVATE vgf_backend extension_tensor)
+  if(TARGET vulkan_compute_api)
+    target_link_libraries(vgf_async_smoke PRIVATE vulkan_compute_api)
+  endif()
+endif()
+
+if(NOT VGF_ASYNC_INSPECT_ONLY)
+  add_executable(vgf_async_qualification qualification.cpp)
+  target_compile_features(vgf_async_qualification PRIVATE cxx_std_17)
+  target_compile_options(vgf_async_qualification PRIVATE -fexceptions)
+  target_include_directories(vgf_async_qualification PRIVATE "${EXECUTORCH_ROOT}/.."
+    "${EXECUTORCH_ROOT}/runtime/core/portable_type/c10"
+    "${EXECUTORCH_ROOT}/backends/vulkan/third-party/Vulkan-Headers/include")
+  target_link_libraries(vgf_async_qualification PRIVATE executorch extension_data_loader extension_tensor vgf_backend vulkan_compute_api)
+endif()
diff --git a/examples/arm/vgf_async/README.md b/examples/arm/vgf_async/README.md
new file mode 100644
index 0000000..aec873c
--- /dev/null
+++ b/examples/arm/vgf_async/README.md
@@ -0,0 +1,307 @@
+# Experimental prepared VGF execution
+
+This local prototype adds an opt-in asynchronous execution API for a loaded,
+static, fully delegated VGF method. It is not a general asynchronous
+`Method::execute()`: ordinary execution remains synchronous. There is no engine
+dependency, scheduler, background worker thread or automatic multi-frame pipeline.
+
+## Ownership and execution
+
+Move the loaded Method into `VgfPreparedMethodResources::method`. Its
+`backing_owner` must strongly own the Program, loader/PTE storage, MemoryManager,
+allocator arenas and any initialization-time tracer/data dependencies. Retaining
+a Method alone is insufficient because its arena is externally allocated.
+The API consumes these resources on success and failure. Do not keep external
+Method or mapped-I/O pointers for concurrent use.
+
+```cpp
+VgfPreparedMethodResources resources;
+resources.backing_owner = model_storage;
+resources.method = std::move(method);
+auto prepared_result = prepare_vgf_method(std::move(resources));
+// Check prepared_result.ok() before accessing it.
+auto prepared = std::move(prepared_result.get());
+const auto context = prepared.context();
+
+VgfPreparedSubmit frame;
+frame.expected_device = context.device;
+frame.expected_queue_family_index = context.queue_family_index;
+// Optional: producer/consumer primary command buffers, binary GPU waits/signals.
+// frame.resources must own all supplied GPU objects and referenced allocations.
+auto submitted = prepared.enqueue(frame);
+// Check submitted.ok(); initialize inputs before enqueue in a real application.
+auto completion = std::move(submitted.get());
+// CPU can do independent work here. Poll, or wait at the actual dependency.
+const VkResult status = completion.poll();
+// VK_NOT_READY is not an execution failure. A timed wait may return VK_TIMEOUT.
+```
+
+The completion token pins the loaded Method and backing even if `prepared` is
+released. One token may be outstanding per prepared graph. Release a completed
+token before submitting again; an old token cannot accidentally observe a newer
+submission. Destruction/reset drains unfinished work rather than cancelling it.
+Required producer signals must eventually be submitted: teardown cannot cancel
+a GPU semaphore dependency that will never be satisfied.
+
+Application GPU-resource owners should retain `prepared.retain_context()` until
+their Vulkan resources are destroyed. This keeps the borrowed device alive.
+Release the completion token to retire its frame-resource reference, including
+when those resources themselves retain the context. The caller remains
+responsible for later consumers outside this submitted batch.
+
+The first implementation accepts only one static delegate instruction whose
+arguments match Method inputs/outputs in order, with isolated VGF-owned mapped
+tensor boundaries. It rejects mixed/partitioned methods, dynamic boundary
+shapes, reordered boundaries and ambiguous allocator identity. Method allocator
+identity is obtained from the owned Method, not supplied independently.
+
+Normal VGF execution and mapped-pointer lookup reject the claimed delegate.
+Factory/release and queue submission use the backend mutex; normal prepared
+fence waits do not hold that mutex. Per-prepared-object operations are serialized,
+so this is not a lock-free API. Error recovery may drain the device; normal
+completion waits only on the graph fence. Completed Method destruction no longer
+waits for unrelated prepared graphs.
+
+## Future integration hooks and current limits
+
+- Optional producer and consumer commands surround VGF in one submission.
+- Binary semaphore waits carry explicit stage masks; signals can establish a
+  downstream GPU dependency. Use stages covering the first dependent access;
+  `ALL_COMMANDS` is a conservative starting point. Timeline semaphores are not
+  supported by this interface yet.
+- Commands/semaphores must belong to the actual device and suitable queue
+  family. The caller supplies compatible commands, memory/image barriers and
+  ownership transfers. Queue operations outside this API need coordinated host
+  synchronization; do not submit independently under unrelated locks.
+- The context is currently VGF-owned. Engine-owned context import and direct
+  GPU boundary buffer views are separate work. Stephen's external-I/O registry
+  for VulkanBackend is not automatically a VGF allocation-sharing API.
+- `write_input`/`read_output` are diagnostic CPU copies with cache maintenance.
+  They do not demonstrate a GPU-resident pre/postprocessing pipeline. Access is
+  rejected while pending, and outputs are available only after successful
+  completion. Initialize every input before enqueue.
+
+## Build the example
+
+Initialize the standard ExecuTorch/Vulkan C++ submodules. Android also needs a
+matching arm64 VGF library installation and a configured ExecuTorch Python build
+environment. From the repository root, with `ANDROID_NDK` and `VGF_INSTALL`
+pointing to those installations:
+
+```sh
+cmake -S examples/arm/vgf_async -B cmake-out-vgf-async -G Ninja \
+  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK/build/cmake/android.toolchain.cmake" \
+  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 -DANDROID_STL=c++_shared \
+  -DCMAKE_BUILD_TYPE=Release -DEXECUTORCH_VGF_ROOT="$VGF_INSTALL" \
+  -DEXECUTORCH_VGF_ZERO_COPY_IO=ON
+cmake --build cmake-out-vgf-async --target vgf_async_smoke --parallel 8
+```
+
+Alternatively configure with `-DVGF_ASYNC_INSPECT_ONLY=ON` in a separate host
+build directory to inspect PTE metadata without Vulkan initialization.
+
+Once staged on an authorized compatible device with runtime shared libraries:
+
+```sh
+./vgf_async_smoke inspect model.pte
+./vgf_async_smoke sync model.pte input.i8 sync-result 100
+./vgf_async_smoke async model.pte input.i8 async-result 100
+```
+
+The runner uses one input, 20 warmups, a repeated fixed input and mapped VGF-owned
+boundaries. Compare every `*-output-N.bin` across modes. It writes per-iteration
+CSV after the loop and reads outputs only at the end. `total_us` is the complete
+host interval; `enqueue_us` alone must not be compared with blocking inference.
+The asynchronous smoke deliberately waits immediately after enqueue to establish
+correctness. It does not measure graphics overlap, temporal NSS quality or a
+full frame pipeline. Output parity and device performance still require a run.
+
+The host tests mock Vulkan/driver dispatch and cover ownership, timeouts, errors,
+token reuse and direct-delegate eligibility. They do not establish driver-level
+correctness. CMake/Buck registrations are provided for the unit tests.
+
+## Typed tensor resource bindings
+
+Use `describe_io(SlotType::Input, index)` to inspect the dense physical layout,
+compiled tensor `VkFormat`, byte size and available buffer usage. Use
+`acquire_io_bindings(VgfIOBindingSetRequest)` to acquire a checked set of retained
+resources. Supply the expected device and queue family plus each slot/index,
+`ExternalIOTarget::Tensor` and the consuming shader's exact physical contract.
+The returned vector follows request order, and each element keeps its slot/index.
+
+By default this API exports delegate-owned buffers. The application-owned
+allocation path below can replace a complete boundary set before acquisition.
+Images, AHardwareBuffers and a named `external_io` set at Method load remain
+unsupported. `io_capabilities()` makes these paths explicit. Staging requests
+return `NotSupported`; mismatched metadata/context or duplicate slots fail
+rather than silently copying. The request is returned as a complete set or an
+error; the backend can retain internal cached views after a failed export.
+
+Each view pins its Method and allocation through the last external consumer.
+Acquiring a set changes neither allocation nor scheduling. Multiple acquired
+sets of the same slot alias the same storage; they are not independent frame
+slots. Acquisition is rejected while a completion token is live or after a
+terminal execution failure. Querying metadata does not guarantee that Vulkan
+will allow the tensor/buffer allocation alias; acquisition checks that too.
+
+This mirrors the slot/target vocabulary of Vulkan ExternalIO while keeping
+VGF-specific ownership and physical tensor constraints explicit. The types
+remain backend-specific; no shared public ABI is proposed by this prototype.
+
+## Legacy direct GPU boundary views
+
+The compatibility API `gpu_buffer(input, index)` returns a retained `VgfGpuBufferView` for a
+compatible owned dense linear one-byte tensor boundary. The backend checks
+strides, tensor/buffer memory-type masks, allocation sizes and dedicated-memory
+requirements before creating an alias. There is no forced memory type or CPU
+copy fallback. The owner pins the Method, backing allocation and buffer view.
+Do not free/rebind the handles or modify descriptors/resources while a token
+is live. CPU access to the diagnostic mapping needs completion plus cache
+maintenance; use `read_output` for ordinary diagnostic readback.
+
+The NSS native harness sets `ET_VGF_PREPARED_GRAPHICS=1` and
+`EXECUTORCH_VGF_FUSED_REQUIRE_GRAPHICS_QUEUE=1` before loading any Method. This
+experimental device-creation option enables checked custom-border-color,
+fragment-store and FP16 capabilities and graph-side shader dependency barriers.
+It must remain fixed for the device lifetime. A general feature-negotiation API
+is future work. Ordinary non-opted-in execution keeps its existing barriers.
+
+`instance()` and `context()` expose borrowed handles; retain the context lease
+through application-resource destruction. `execute_commands()` submits and
+waits for auxiliary uploads/readbacks under the same queue synchronization as
+VGF. It rejects calls while a completion token is live, reuses a private fence,
+and holds no backend queue mutex during normal completion waits.
+
+The workspace harness in `experiments/nss-async/` uses these APIs for NSS
+preprocessing, the neural graph and temporal reconstruction. Combined mode
+submits the three command buffers once. Deferred mode returns a token to the
+caller and waits before dependent output/history access. Neither mode proves
+concurrent graphics/NX overlap. The temporal GPU buffer-to-image copy remains.
+
+A signaled external semaphore is not proof that a downstream consumer has
+finished. If external work outlives the returned completion token, its owner
+must retain the context/buffer leases until that consumer also completes.
+Binary wait/signal propagation is host-tested; the NSS device campaign uses
+one ordered queue without external semaphore dependencies.
+
+## Dependency and CPU scheduling qualification
+
+The Android `vgf_async_qualification` target exercises two independent prepared
+NSS graphs on the same backend queue. Graph A signals a binary semaphore that
+B waits on; B signals a second semaphore consumed by the next A submission.
+Both graphs are enqueued before either is waited on. It checks both outputs
+against an isolated reference on every iteration, then retires both tokens.
+This is a same-queue dependency test, not proof of cross-queue GPU overlap.
+
+```sh
+LD_LIBRARY_PATH=. ./vgf_async_qualification dependencies model.pte input.i8 deps 32 0
+LD_LIBRARY_PATH=. ./vgf_async_qualification serial model.pte input.i8 serial 100 500000
+LD_LIBRARY_PATH=. ./vgf_async_qualification overlap model.pte input.i8 overlap 100 500000
+```
+
+The last argument is a fixed iteration count for a **synthetic independent CPU
+checksum task**. Volatile input reads prevent dead-code elimination; recorded
+checksums must match across schedules. `serial` waits for the graph before
+performing this work. `overlap` runs it after enqueue and waits afterward.
+CSV reports enqueue, actual CPU work, fence wait and complete combined latency.
+Twenty warmups are excluded from each timing run; dependency runs are correctness
+checks and include output verification outside their reported queue interval.
+No shaders, renderer, pacing, or engine work is included in these measurements.
+
+`layers` enumerates discoverable Vulkan layers and returns 2 if Khronos
+validation is absent. Enumeration does not activate a layer. Android layer
+loading differs from desktop; merely placing a library in `LD_LIBRARY_PATH`
+is not evidence of validation coverage.
+
+Duplicate wait or signal semaphores in a request are rejected before submission.
+The caller still owns valid binary-semaphore state and must avoid unsatisfiable
+GPU dependencies; this prototype does not infer or repair a dependency graph.
+
+For a better-controlled timing comparison, use `paired` with an explicitly
+available CPU selected by `NSS_QUAL_CPU`:
+
+```sh
+NSS_QUAL_CPU=9 LD_LIBRARY_PATH=. ./vgf_async_qualification paired model.pte input.i8 paired 200 500000
+```
+
+This pins the calling thread after Vulkan/graph initialization. It does not
+change frequency policy or existing worker-thread affinity. Each iteration
+runs both schedules with the same checksum seed; their order alternates on
+successive pairs. Twenty warmup pairs precede measured rows. The CSV's `mode`
+column identifies the actual schedule. Compare paired checksums and completed
+combined latency, and inspect CPU-work duration for residual frequency effects.
+CPU indices are device-specific; an unavailable CPU fails before measurement.
+
+
+The qualification runner now validates typed bindings before its neural checks.
+`retirement` mode also uses typed output sets for the external GPU consumer:
+
+```sh
+LD_LIBRARY_PATH=. ./vgf_async_qualification retirement model.pte input.i8 retirement 10 0
+```
+
+Expect `BINDING_PASS` and ten `RETIREMENT_PASS` lines. Compare both final neural
+output binaries to the synchronous reference. These tests do not enable Vulkan
+validation layers or qualify arbitrary imported allocations.
+
+
+## Application-owned allocation binding
+
+`describe_external_io(slot, index)` reports physical tensor and allocation
+requirements. Allocate a normal buffer and compatible same-device memory, retain
+an independent `retain_device()` lease in the allocation owner, and call
+`bind_external_io(VgfExternalIOBindingSetRequest)` once with every input/output.
+Do this before exporting any buffers or starting execution. See
+`application_allocations.h` for an example using nonzero allocation offsets.
+
+The allocation owner must not capture the prepared graph or `retain_context()`;
+that would create an ownership cycle. It must provide truthful immutable buffer,
+memory, offset, size, type, usage and allocation-history metadata. Vulkan cannot
+query the original buffer/memory association from a raw handle. No arbitrary
+external-memory handle, dedicated, protected or image import is supported.
+
+After binding, `acquire_io_bindings` exposes the exact supplied buffers and
+reports their memory offsets. Host convenience `write_input`/`read_output` calls
+are disabled to prevent access to the old owned boundaries. Use the application's
+mapping with cache maintenance or GPU producer/consumer commands. There is no
+unbind or dynamic rebind; recreate the prepared graph for a different set.
+
+```sh
+LD_LIBRARY_PATH=. ./vgf_async_qualification external model.pte input.i8 external 10 0
+```
+
+Expect ten `EXTERNAL_PASS` lines. This test poisons the original input and new
+outputs, verifies application buffer identity and numerical parity, rejects a
+misaligned allocation, and checks that an allocation can outlive the graph.
+It does not enable Vulkan validation layers or qualify engine-owned contexts.
+
+The original owned allocations remain until teardown. Binding at graph
+construction through a future named load-time registry should avoid this
+extra storage; no such registration path is claimed here.
+
+
+### Named load-time allocation provider
+
+`VGFExternalIO.h` adds a local VGF registration API. Register a complete typed
+boundary set and a noexcept allocation callback, then select its name with
+`BackendOptions` key `external_io` for `VgfBackend` before Method loading.
+The callback receives actual tensor requirements and a device-only lifetime lease.
+It may allocate compatible Vulkan buffers/memory but must not re-enter ET/VGF,
+submit work, or overwrite prior retained allocation owners under the init mutex.
+
+The initial tensors bind directly to application storage. No original owned
+boundary memory is allocated. One live delegate claims each name; failure and
+Method teardown release the claim. Unregistering a live name is rejected.
+The prototype accepts complete direct-static dense INT8 mapped normal same-device
+boundaries only. No images, external handles, application devices or dynamic rebind.
+
+Registered Method::execute remains synchronous and uses registered resources;
+CPU tensor arguments carry metadata and are not copied. Prepared execution remains
+an orthogonal asynchronous API. Flush/invalidate mapped memory explicitly, or use
+GPU dependencies. The registered graph is already bound/frozen.
+
+`vgf_async_qualification registered MODEL INPUT PREFIX 10 0` tests the ordinary
+allocation control, partial-load failure, exclusive claims, synchronous parity
+with poisoned CPU tensor storage, asynchronous parity and retirement with nonzero
+offsets. It checks that an application allocation can outlive its graph/device
+owner. `application_allocations.h` supplies the NSS-specific example provider.
diff --git a/examples/arm/vgf_async/application_allocations.h b/examples/arm/vgf_async/application_allocations.h
new file mode 100644
index 0000000..039a7d0
--- /dev/null
+++ b/examples/arm/vgf_async/application_allocations.h
@@ -0,0 +1,196 @@
+/* Copyright 2026 Arm Limited and/or its affiliates.
+ * SPDX-License-Identifier: BSD-3-Clause
+ */
+#pragma once
+#include <executorch/backends/arm/runtime/VGFExternalIO.h>
+#include <executorch/backends/arm/runtime/VGFPreparedExecution.h>
+#include <algorithm>
+#include <array>
+#include <limits>
+#include <stdexcept>
+
+namespace vgf_example {
+namespace vgf = executorch::backends::vgf;
+inline void check(bool ok, const char* message) {
+  if (!ok)
+    throw std::runtime_error(message);
+}
+// Application-owned buffer/memory, with a device-only lease (no graph cycle).
+struct Allocation {
+  std::shared_ptr<void> device_owner;
+  VkDevice device = VK_NULL_HANDLE;
+  VkBuffer buffer = VK_NULL_HANDLE;
+  VkDeviceMemory memory = VK_NULL_HANDLE;
+  void* mapped = nullptr;
+  ~Allocation() {
+    if (mapped)
+      vkUnmapMemory(device, memory);
+    if (buffer)
+      vkDestroyBuffer(device, buffer, nullptr);
+    if (memory)
+      vkFreeMemory(device, memory, nullptr);
+  }
+};
+inline vgf::VgfApplicationAllocation allocate_one(
+    const vgf::VgfFusedDeviceContext& context,
+    std::shared_ptr<void> device_owner,
+    const vgf::VgfExternalIORequirements& requirements) {
+  VkPhysicalDeviceMemoryProperties properties;
+  vkGetPhysicalDeviceMemoryProperties(context.physical_device, &properties);
+  auto a = std::make_shared<Allocation>();
+  a->device_owner = std::move(device_owner);
+  a->device = context.device;
+  check(bool(a->device_owner), "Device-only lease unavailable");
+  VkBufferCreateInfo info{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
+  info.size = requirements.tensor.bytes;
+  info.usage = requirements.tensor.usage;
+  info.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
+  check(
+      vkCreateBuffer(a->device, &info, nullptr, &a->buffer) == VK_SUCCESS,
+      "Application buffer creation failed");
+  VkMemoryDedicatedRequirements dedicated{
+      VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};
+  VkMemoryRequirements2 buffer{
+      VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2, &dedicated};
+  VkBufferMemoryRequirementsInfo2 bi{
+      VK_STRUCTURE_TYPE_BUFFER_MEMORY_REQUIREMENTS_INFO_2};
+  bi.buffer = a->buffer;
+  vkGetBufferMemoryRequirements2(a->device, &bi, &buffer);
+  check(!dedicated.requiresDedicatedAllocation, "Dedicated buffer unsupported");
+  const auto& tensor = requirements.memory;
+  const auto compatible =
+      tensor.memoryTypeBits & buffer.memoryRequirements.memoryTypeBits;
+  uint32_t type = UINT32_MAX;
+  for (uint32_t j = 0; j < properties.memoryTypeCount; ++j) {
+    const auto flags = properties.memoryTypes[j].propertyFlags;
+    if ((compatible & (1u << j)) &&
+        (flags & VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT) &&
+        !(flags &
+          (VK_MEMORY_PROPERTY_PROTECTED_BIT |
+           VK_MEMORY_PROPERTY_LAZILY_ALLOCATED_BIT))) {
+      type = j;
+      if (flags & VK_MEMORY_PROPERTY_HOST_CACHED_BIT)
+        break;
+    }
+  }
+  check(type != UINT32_MAX, "No compatible mapped application memory");
+  // Exercise nonzero offsets. Vulkan resource alignments are powers of two.
+  const auto offset =
+      std::max(tensor.alignment, buffer.memoryRequirements.alignment);
+  const auto bytes = std::max(tensor.size, buffer.memoryRequirements.size);
+  check(
+      offset && bytes <= std::numeric_limits<VkDeviceSize>::max() - offset,
+      "Allocation size overflow");
+  VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
+  ai.allocationSize = bytes + offset;
+  ai.memoryTypeIndex = type;
+  check(
+      vkAllocateMemory(a->device, &ai, nullptr, &a->memory) == VK_SUCCESS,
+      "Application memory allocation failed");
+  check(
+      vkBindBufferMemory(a->device, a->buffer, a->memory, offset) == VK_SUCCESS,
+      "Application buffer binding failed");
+  check(
+      vkMapMemory(a->device, a->memory, 0, VK_WHOLE_SIZE, 0, &a->mapped) ==
+          VK_SUCCESS,
+      "Application mapping failed");
+  vgf::VgfApplicationAllocation allocation;
+  allocation.owner = a;
+  allocation.buffer = a->buffer;
+  allocation.memory = a->memory;
+  allocation.memory_offset = offset;
+  allocation.allocation_bytes = ai.allocationSize;
+  allocation.buffer_bytes = info.size;
+  allocation.memory_type_index = type;
+  allocation.usage = info.usage;
+  allocation.mapped_base = a->mapped;
+  return allocation;
+}
+inline vgf::VgfExternalIOBindingSetRequest allocate_io(
+    vgf::VgfPreparedExecution& execution,
+    size_t inputs,
+    size_t outputs) {
+  vgf::VgfExternalIOBindingSetRequest request;
+  const auto context = execution.context();
+  request.expected_device = context.device;
+  request.expected_queue_family_index = context.queue_family_index;
+  for (size_t i = 0; i < inputs + outputs; ++i) {
+    const auto slot = i < inputs ? vgf::SlotType::Input : vgf::SlotType::Output;
+    const auto index = i < inputs ? i : i - inputs;
+    auto requirements = execution.describe_external_io(slot, index);
+    check(requirements.ok(), "External allocation requirements unavailable");
+    request.bindings.push_back(
+        {{slot, index, vgf::ExternalIOTarget::Tensor, requirements->tensor},
+         allocate_one(context, execution.retain_device(), requirements.get())});
+  }
+  return request;
+}
+// The example retains allocations for synchronous Method I/O and qualification.
+// Production applications may retain only the resources needed by their
+// shaders.
+struct RegisteredAllocations {
+  std::array<vgf::VgfApplicationAllocation, 3> allocations;
+  std::vector<std::weak_ptr<void>> owners;
+  VkDevice device = VK_NULL_HANDLE;
+  size_t calls = 0;
+  size_t fail_call = 0;
+  size_t misalign_call =
+      0; // Qualification fault; rejected before Vulkan binding.
+};
+inline vgf::VgfExternalIORegistration nss_registration(
+    const std::shared_ptr<RegisteredAllocations>& state) {
+  vgf::VgfExternalIORegistration result;
+  const std::array<std::vector<int64_t>, 3> shapes{
+      {{1, 544, 960, 12}, {1, 136, 240, 36}, {1, 544, 960, 4}}};
+  for (size_t i = 0; i < shapes.size(); ++i) {
+    size_t bytes = 1;
+    for (auto dim : shapes[i])
+      bytes *= size_t(dim);
+    result.bindings.push_back(
+        {i ? vgf::SlotType::Output : vgf::SlotType::Input,
+         i ? i - 1 : 0,
+         vgf::ExternalIOTarget::Tensor,
+         {shapes[i],
+          VK_FORMAT_R8_SINT,
+          bytes,
+          VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
+              VK_BUFFER_USAGE_TRANSFER_SRC_BIT |
+              VK_BUFFER_USAGE_TRANSFER_DST_BIT}});
+  }
+  result.user_data = state;
+  result.allocate =
+      [](void* opaque,
+         const vgf::VgfAllocationContext& context,
+         vgf::SlotType slot,
+         size_t index,
+         const vgf::VgfExternalIORequirements& requirements) noexcept
+      -> executorch::runtime::Result<vgf::VgfApplicationAllocation> {
+    auto& state = *static_cast<RegisteredAllocations*>(opaque);
+    if (++state.calls == state.fail_call)
+      return executorch::runtime::Error::MemoryAllocationFailed;
+    const size_t position = slot == vgf::SlotType::Input ? index : index + 1;
+    if (position >= state.allocations.size() ||
+        state.allocations[position].owner)
+      return executorch::runtime::Error::InvalidState;
+    try {
+      auto allocation =
+          allocate_one(context.device, context.device_owner, requirements);
+      state.device = context.device.device;
+      state.owners.push_back(allocation.owner);
+      state.allocations[position] = allocation;
+      if (state.calls == state.misalign_call)
+        ++allocation.memory_offset;
+      return allocation;
+    } catch (...) {
+      return executorch::runtime::Error::MemoryAllocationFailed;
+    }
+  };
+  return result;
+}
+struct RegistrationGuard {
+  const char* name;
+  ~RegistrationGuard() {
+    vgf::unregister_external_io(name);
+  }
+};
+} // namespace vgf_example
diff --git a/examples/arm/vgf_async/qualification.cpp b/examples/arm/vgf_async/qualification.cpp
new file mode 100644
index 0000000..9b11dfc
--- /dev/null
+++ b/examples/arm/vgf_async/qualification.cpp
@@ -0,0 +1,1044 @@
+/* Copyright 2026 Arm Limited and/or its affiliates.
+ * SPDX-License-Identifier: BSD-3-Clause
+ */
+#include <executorch/backends/arm/runtime/VGFPreparedExecution.h>
+#include <executorch/extension/data_loader/file_data_loader.h>
+#include <executorch/extension/tensor/tensor_ptr.h>
+#include <executorch/runtime/executor/program.h>
+#include <executorch/runtime/platform/runtime.h>
+#include <sched.h>
+#include <array>
+#include <chrono>
+#include <cstdio>
+#include <cstdlib>
+#include <executorch/backends/arm/runtime/VGFSharedDevice.h>
+#include <executorch/backends/vulkan_shared/runtime/SharedVulkanDeviceRegistry.h>
+#include <cstring>
+#include <fstream>
+#include <stdexcept>
+#include <string>
+#include "application_allocations.h"
+using namespace executorch::runtime;
+namespace shared_vk = executorch::backends::vulkan_shared;
+struct SharedRegistration {
+  shared_vk::SharedVulkanDevicePtr device;
+  ~SharedRegistration() {
+    auto& registry = shared_vk::SharedVulkanDeviceRegistry::Get();
+    const shared_vk::SharedVulkanDeviceKey key{"nss-tests", 0};
+    if (registry.lookup(key) == device) {
+      (void)registry.unregister_device(key);
+    }
+  }
+};
+namespace ext = executorch::extension;
+namespace vgf = executorch::backends::vgf;
+using Clock = std::chrono::steady_clock;
+static void require(bool ok, const char* message) {
+  if (!ok)
+    throw std::runtime_error(message);
+}
+static double ms(Clock::time_point a, Clock::time_point b) {
+  return std::chrono::duration<double, std::milli>(b - a).count();
+}
+struct Storage {
+  // Destruction order: manager/allocators/storage -> Program -> loader.
+  std::unique_ptr<ext::FileDataLoader> loader;
+  std::unique_ptr<Program> program;
+  ext::TensorPtr input_tensor;
+  std::vector<uint8_t> cpu_input;
+  std::vector<std::vector<uint8_t>> cpu_outputs;
+  std::vector<uint8_t> arena;
+  std::unique_ptr<MemoryAllocator> allocator;
+  std::vector<std::vector<uint8_t>> planned_storage;
+  std::vector<Span<uint8_t>> spans;
+  std::unique_ptr<HierarchicalAllocator> planned;
+  std::unique_ptr<MemoryManager> manager;
+  BackendOptions<3> options;
+  LoadBackendOptionsMap backend_options;
+};
+
+struct Fixture {
+  vgf::VgfPreparedExecution execution;
+  std::vector<size_t> output_sizes;
+};
+static Fixture load(
+    const char* model,
+    const std::vector<uint8_t>& input,
+    const char* name = nullptr,
+    vgf_example::RegisteredAllocations* registered = nullptr,
+    const std::vector<std::vector<uint8_t>>* expected = nullptr) {
+  auto storage = std::make_shared<Storage>();
+  auto loader = ext::FileDataLoader::from(model);
+  require(loader.ok(), "Cannot open PTE");
+  storage->loader =
+      std::make_unique<ext::FileDataLoader>(std::move(loader.get()));
+  auto program = Program::load(storage->loader.get());
+  require(program.ok(), "Cannot load PTE");
+  storage->program = std::make_unique<Program>(std::move(program.get()));
+  auto meta = storage->program->method_meta("forward");
+  require(meta.ok(), "No forward method");
+  require(
+      meta->is_direct_static_delegate("VgfBackend") && meta->num_inputs() == 1,
+      "Unsupported graph");
+  storage->arena.resize(16 * 1024 * 1024);
+  storage->allocator = std::make_unique<MemoryAllocator>(
+      storage->arena.size(), storage->arena.data());
+  storage->planned_storage.reserve(meta->num_memory_planned_buffers());
+  for (size_t i = 0; i < meta->num_memory_planned_buffers(); ++i) {
+    auto bytes = meta->memory_planned_buffer_size(i);
+    require(bytes.ok(), "Cannot inspect planned buffers");
+    storage->planned_storage.emplace_back(bytes.get());
+    auto& buffer = storage->planned_storage.back();
+    storage->spans.emplace_back(buffer.data(), buffer.size());
+  }
+  storage->planned = std::make_unique<HierarchicalAllocator>(
+      Span<Span<uint8_t>>(storage->spans.data(), storage->spans.size()));
+  storage->manager = std::make_unique<MemoryManager>(
+      storage->allocator.get(), storage->planned.get());
+  auto& options = storage->options;
+  auto& backend_options = storage->backend_options;
+  require(options.set_option("vulkan_shared_device_name", "nss-tests") == Error::Ok &&
+          options.set_option("vulkan_shared_device_mode", "lookup_only") == Error::Ok, "Shared device options failed");
+  if (name) {
+    options.set_option(vgf::kExternalIOOption, name);
+  }
+  backend_options.set_options("VgfBackend", options.view());
+  auto loaded = storage->program->load_method(
+      "forward",
+      storage->manager.get(),
+      nullptr,
+      nullptr,
+      &backend_options);
+  require(loaded.ok(), "Method load failed");
+  auto method = std::make_unique<Method>(std::move(loaded.get()));
+
+  Fixture f;
+  for (size_t i = 0; i < meta->num_outputs(); ++i)
+    f.output_sizes.push_back(meta->output_tensor_meta(i)->nbytes());
+  if (registered && expected) {
+    // CPU tensor arguments carry metadata only. Poison them to prove that the
+    // registered GPU buffers are used and no hidden boundary copy occurs.
+    storage->cpu_input.assign(input.size(), 0x5a);
+    auto info = meta->input_tensor_meta(0);
+    auto sizes = info->sizes();
+    auto order = info->dim_order();
+    storage->input_tensor = ext::make_tensor_ptr(
+        {sizes.begin(), sizes.end()},
+        storage->cpu_input.data(),
+        {order.begin(), order.end()},
+        {},
+        info->scalar_type());
+    require(
+        method->set_input(EValue(*storage->input_tensor), 0) == Error::Ok,
+        "Set input metadata failed");
+    for (size_t i = 0; i < f.output_sizes.size(); ++i) {
+      storage->cpu_outputs.emplace_back(f.output_sizes[i], 0xa5);
+      require(
+          method->set_output_data_ptr(
+              storage->cpu_outputs.back().data(), f.output_sizes[i], i) ==
+              Error::Ok,
+          "Set output metadata failed");
+    }
+    for (size_t i = 0; i < registered->allocations.size(); ++i) {
+      auto& a = registered->allocations[i];
+      auto* data = static_cast<uint8_t*>(a.mapped_base) + a.memory_offset;
+      if (i == 0)
+        std::memcpy(data, input.data(), input.size());
+      else
+        std::memset(data, 0xa5, a.buffer_bytes);
+      VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};
+      range.memory = a.memory;
+      range.size = VK_WHOLE_SIZE;
+      require(
+          vkFlushMappedMemoryRanges(registered->device, 1, &range) ==
+              VK_SUCCESS,
+          "Registered flush failed");
+    }
+    require(
+        method->execute() == Error::Ok,
+        "Registered synchronous execute failed");
+    for (size_t i = 0; i < expected->size(); ++i) {
+      auto& a = registered->allocations[i + 1];
+      VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};
+      range.memory = a.memory;
+      range.size = VK_WHOLE_SIZE;
+      require(
+          vkInvalidateMappedMemoryRanges(registered->device, 1, &range) ==
+              VK_SUCCESS,
+          "Registered invalidate failed");
+      require(
+          std::memcmp(
+              static_cast<uint8_t*>(a.mapped_base) + a.memory_offset,
+              (*expected)[i].data(),
+              (*expected)[i].size()) == 0,
+          "Synchronous registered output mismatch");
+      require(
+          std::all_of(
+              storage->cpu_outputs[i].begin(),
+              storage->cpu_outputs[i].end(),
+              [](uint8_t v) { return v == 0xa5; }),
+          "Unexpected CPU output copy");
+    }
+    std::printf("REGISTERED_SYNC_PASS exact_outputs=2 cpu_boundary_copies=0\n");
+  }
+  vgf::VgfPreparedMethodResources resources;
+  resources.backing_owner = storage;
+  resources.method = std::move(method);
+  auto p = vgf::prepare_vgf_method(std::move(resources));
+  require(p.ok(), "Prepare failed");
+  f.execution = std::move(p.get());
+  if (!name)
+    require(
+        f.execution.write_input(0, input.data(), input.size()) == Error::Ok,
+        "Input upload failed");
+  return f;
+}
+static vgf::VgfPreparedSubmit request(Fixture& f) {
+  vgf::VgfPreparedSubmit r;
+  r.expected_device = f.execution.context().device;
+  r.expected_queue_family_index = f.execution.context().queue_family_index;
+  return r;
+}
+static std::vector<std::vector<uint8_t>> read(Fixture& f) {
+  std::vector<std::vector<uint8_t>> result;
+  for (size_t i = 0; i < f.output_sizes.size(); ++i) {
+    result.emplace_back(f.output_sizes[i]);
+    auto& b = result.back();
+    require(
+        f.execution.read_output(i, b.data(), b.size()) == Error::Ok,
+        "Readback failed");
+  }
+  return result;
+}
+static void wait(vgf::VgfCompletion& c) {
+  require(
+      c.wait(60'000'000'000ull) == VK_SUCCESS,
+      "Completion timed out or failed");
+}
+struct Semaphores {
+  std::shared_ptr<void> owner_a, owner_b;
+  VkDevice device = VK_NULL_HANDLE;
+  VkSemaphore forward = VK_NULL_HANDLE, backward = VK_NULL_HANDLE;
+  ~Semaphores() {
+    if (backward)
+      vkDestroySemaphore(device, backward, nullptr);
+    if (forward)
+      vkDestroySemaphore(device, forward, nullptr);
+  }
+};
+struct ConsumerResources : Semaphores {
+  std::array<vgf::VgfGpuBufferView, 4> views;
+  VkCommandPool pool = VK_NULL_HANDLE;
+  VkCommandBuffer command = VK_NULL_HANDLE;
+  VkBuffer copy = VK_NULL_HANDLE;
+  VkDeviceMemory memory = VK_NULL_HANDLE;
+  void* mapped = nullptr;
+  bool coherent = false;
+  ~ConsumerResources() {
+    if (pool)
+      vkDestroyCommandPool(device, pool, nullptr);
+    if (mapped)
+      vkUnmapMemory(device, memory);
+    if (copy)
+      vkDestroyBuffer(device, copy, nullptr);
+    if (memory)
+      vkFreeMemory(device, memory, nullptr);
+  }
+};
+static std::shared_ptr<ConsumerResources> consumer(Fixture& a, Fixture& b) {
+  auto r = std::make_shared<ConsumerResources>();
+  r->device = a.execution.context().device;
+  r->owner_a = a.execution.retain_context();
+  r->owner_b = b.execution.retain_context();
+  require(
+      r->device == b.execution.context().device, "Different consumer device");
+  for (size_t graph = 0; graph < 2; ++graph) {
+    auto& execution = (graph == 0 ? a : b).execution;
+    vgf::VgfIOBindingSetRequest request;
+    request.expected_device = r->device;
+    request.expected_queue_family_index =
+        execution.context().queue_family_index;
+    for (size_t i = 0; i < 2; ++i) {
+      auto description = execution.describe_io(vgf::SlotType::Output, i);
+      require(description.ok(), "Cannot describe consumer output");
+      require(description->format == VK_FORMAT_R8_SINT, "Expected INT8 output");
+      request.bindings.push_back(
+          {vgf::SlotType::Output,
+           i,
+           vgf::ExternalIOTarget::Tensor,
+           std::move(description.get())});
+    }
+    auto bindings = execution.acquire_io_bindings(request);
+    require(bindings.ok(), "Cannot acquire consumer bindings");
+    for (size_t i = 0; i < 2; ++i)
+      r->views[graph * 2 + i] = std::move(bindings->bindings[i].resource);
+  }
+  VkSemaphoreCreateInfo si{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
+  require(
+      vkCreateSemaphore(r->device, &si, nullptr, &r->forward) == VK_SUCCESS,
+      "Semaphore create failed");
+  VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
+  bi.size = r->views[0].bytes;
+  bi.usage = VK_BUFFER_USAGE_TRANSFER_DST_BIT;
+  bi.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
+  require(
+      vkCreateBuffer(r->device, &bi, nullptr, &r->copy) == VK_SUCCESS,
+      "Consumer buffer failed");
+  VkMemoryRequirements req;
+  vkGetBufferMemoryRequirements(r->device, r->copy, &req);
+  VkPhysicalDeviceMemoryProperties props;
+  vkGetPhysicalDeviceMemoryProperties(
+      a.execution.context().physical_device, &props);
+  uint32_t type = UINT32_MAX;
+  for (uint32_t i = 0; i < props.memoryTypeCount; ++i)
+    if ((req.memoryTypeBits & (1u << i)) &&
+        (props.memoryTypes[i].propertyFlags &
+         VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)) {
+      type = i;
+      break;
+    }
+  require(type != UINT32_MAX, "No host-visible consumer buffer");
+  r->coherent = bool(
+      props.memoryTypes[type].propertyFlags &
+      VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
+  VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
+  ai.allocationSize = req.size;
+  ai.memoryTypeIndex = type;
+  require(
+      vkAllocateMemory(r->device, &ai, nullptr, &r->memory) == VK_SUCCESS,
+      "Consumer allocation failed");
+  require(
+      vkBindBufferMemory(r->device, r->copy, r->memory, 0) == VK_SUCCESS,
+      "Consumer binding failed");
+  require(
+      vkMapMemory(r->device, r->memory, 0, VK_WHOLE_SIZE, 0, &r->mapped) ==
+          VK_SUCCESS,
+      "Consumer map failed");
+  VkCommandPoolCreateInfo pi{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
+  pi.queueFamilyIndex = a.execution.context().queue_family_index;
+  require(
+      vkCreateCommandPool(r->device, &pi, nullptr, &r->pool) == VK_SUCCESS,
+      "Consumer pool failed");
+  VkCommandBufferAllocateInfo ci{
+      VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
+  ci.commandPool = r->pool;
+  ci.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
+  ci.commandBufferCount = 1;
+  require(
+      vkAllocateCommandBuffers(r->device, &ci, &r->command) == VK_SUCCESS,
+      "Consumer command allocation failed");
+  VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
+  begin.flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
+  require(
+      vkBeginCommandBuffer(r->command, &begin) == VK_SUCCESS,
+      "Consumer begin failed");
+  VkMemoryBarrier2 barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER_2};
+  barrier.srcStageMask = VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT;
+  barrier.srcAccessMask = VK_ACCESS_2_MEMORY_WRITE_BIT;
+  barrier.dstStageMask = VK_PIPELINE_STAGE_2_TRANSFER_BIT;
+  barrier.dstAccessMask = VK_ACCESS_2_TRANSFER_READ_BIT;
+  VkDependencyInfo dependency{VK_STRUCTURE_TYPE_DEPENDENCY_INFO};
+  dependency.memoryBarrierCount = 1;
+  dependency.pMemoryBarriers = &barrier;
+  vkCmdPipelineBarrier2(r->command, &dependency);
+  VkBufferCopy region{0, 0, r->views[0].bytes};
+  vkCmdCopyBuffer(r->command, r->views[0].buffer, r->copy, 1, &region);
+  barrier.srcStageMask = VK_PIPELINE_STAGE_2_TRANSFER_BIT;
+  barrier.srcAccessMask = VK_ACCESS_2_TRANSFER_WRITE_BIT;
+  barrier.dstStageMask = VK_PIPELINE_STAGE_2_HOST_BIT;
+  barrier.dstAccessMask = VK_ACCESS_2_HOST_READ_BIT;
+  vkCmdPipelineBarrier2(r->command, &dependency);
+  require(vkEndCommandBuffer(r->command) == VK_SUCCESS, "Consumer end failed");
+  return r;
+}
+static void retire_test(
+    const char* model,
+    const std::vector<uint8_t>& input,
+    const std::vector<std::vector<uint8_t>>& expected,
+    int cycles) {
+  for (int cycle = 0; cycle < cycles; ++cycle) {
+    std::weak_ptr<void> weak_a, weak_b;
+    {
+      auto a = load(model, input);
+      auto b = load(model, input);
+      auto resources = consumer(a, b);
+      weak_a = resources->owner_a;
+      weak_b = resources->owner_b;
+      auto ra = request(a);
+      auto rb = request(b);
+      ra.resources = rb.resources = resources;
+      ra.signals = {resources->forward};
+      rb.waits = {{resources->forward, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT}};
+      rb.consumer = resources->command;
+      auto ca = a.execution.enqueue(ra);
+      require(ca.ok(), "Retirement A enqueue failed");
+      auto cb = b.execution.enqueue(rb);
+      require(cb.ok(), "Retirement consumer enqueue failed");
+      a.execution = {};
+      b.execution = {};
+      require(
+          !weak_a.expired() && !weak_b.expired(),
+          "Premature Method retirement");
+      wait(cb.get());
+      wait(ca.get());
+      ca->reset();
+      cb->reset();
+      VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};
+      range.memory = resources->memory;
+      range.size = VK_WHOLE_SIZE;
+      if (!resources->coherent)
+        require(
+            vkInvalidateMappedMemoryRanges(resources->device, 1, &range) ==
+                VK_SUCCESS,
+            "Consumer invalidate failed");
+      require(
+          std::memcmp(
+              resources->mapped, expected[0].data(), expected[0].size()) == 0,
+          "External consumer output mismatch");
+      for (size_t i = 0; i < 4; ++i) {
+        const auto& v = resources->views[i];
+        range.memory = v.memory;
+        if (!v.coherent)
+          require(
+              vkInvalidateMappedMemoryRanges(resources->device, 1, &range) ==
+                  VK_SUCCESS,
+              "View invalidate failed");
+        require(
+            v.bytes == expected[i % 2].size() &&
+                std::memcmp(v.mapped, expected[i % 2].data(), v.bytes) == 0,
+            "Retained graph output mismatch");
+      }
+    }
+    require(
+        weak_a.expired() && weak_b.expired(),
+        "Prepared Method owner leaked after resource retirement");
+    std::printf(
+        "RETIREMENT_PASS cycle=%d consumer_bytes=%zu\n",
+        cycle,
+        expected[0].size());
+  }
+}
+static void binding_test(Fixture& f, const std::vector<uint8_t>& input) {
+  vgf::VgfIOBindingSetRequest request;
+  request.expected_device = f.execution.context().device;
+  request.expected_queue_family_index =
+      f.execution.context().queue_family_index;
+  for (size_t i = 0; i < 3; ++i) {
+    auto slot = i == 0 ? vgf::SlotType::Input : vgf::SlotType::Output;
+    const size_t index = i == 0 ? 0 : i - 1;
+    auto description = f.execution.describe_io(slot, index);
+    require(
+        description.ok() && description->format == VK_FORMAT_R8_SINT,
+        "INT8 physical metadata missing");
+    request.bindings.push_back(
+        {slot,
+         index,
+         vgf::ExternalIOTarget::Tensor,
+         std::move(description.get())});
+  }
+  auto wrong = request;
+  wrong.bindings.back().expected.format = VK_FORMAT_R8_UINT;
+  require(
+      f.execution.acquire_io_bindings(wrong).error() == Error::InvalidArgument,
+      "Signedness mismatch accepted");
+  wrong = request;
+  wrong.bindings.push_back(wrong.bindings[0]);
+  require(
+      f.execution.acquire_io_bindings(wrong).error() == Error::InvalidArgument,
+      "Duplicate binding accepted");
+  wrong = request;
+  wrong.bindings[0].target = vgf::ExternalIOTarget::Staging;
+  require(
+      f.execution.acquire_io_bindings(wrong).error() == Error::NotSupported,
+      "Staging silently accepted");
+  auto bindings = f.execution.acquire_io_bindings(request);
+  require(bindings.ok(), "Typed binding acquisition failed");
+  auto& in = bindings->bindings[0].resource;
+  require(in.bytes == input.size() && in.mapped, "Input binding mismatch");
+  // Exercise the exported input resource, not the diagnostic write_input API.
+  std::memcpy(in.mapped, input.data(), input.size());
+  if (!in.coherent) {
+    VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};
+    range.memory = in.memory;
+    range.size = VK_WHOLE_SIZE;
+    require(
+        vkFlushMappedMemoryRanges(request.expected_device, 1, &range) ==
+            VK_SUCCESS,
+        "Input binding flush failed");
+  }
+  std::printf(
+      "BINDING_PASS inputs=1 outputs=2 format=R8_SINT rejected=signedness,duplicate,staging\n");
+}
+
+struct GpuExchange {
+  VkDevice device = VK_NULL_HANDLE;
+  VkCommandPool pool = VK_NULL_HANDLE;
+  std::array<VkCommandBuffer, 2> commands{};
+  vgf::VgfExternalIOBindingSetRequest staging;
+  vgf::VgfIOBindingSet views;
+  ~GpuExchange() {
+    if (pool)
+      vkDestroyCommandPool(device, pool, nullptr);
+  }
+};
+static void gpu_barrier(
+    VkCommandBuffer command,
+    VkPipelineStageFlags2 source,
+    VkAccessFlags2 source_access,
+    VkPipelineStageFlags2 destination,
+    VkAccessFlags2 destination_access) {
+  VkMemoryBarrier2 barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER_2};
+  barrier.srcStageMask = source;
+  barrier.srcAccessMask = source_access;
+  barrier.dstStageMask = destination;
+  barrier.dstAccessMask = destination_access;
+  VkDependencyInfo dependency{VK_STRUCTURE_TYPE_DEPENDENCY_INFO};
+  dependency.memoryBarrierCount = 1;
+  dependency.pMemoryBarriers = &barrier;
+  vkCmdPipelineBarrier2(command, &dependency);
+}
+static std::shared_ptr<GpuExchange> make_exchange(
+    Fixture& fixture,
+    const vgf::VgfIOBindingSet& views,
+    const std::vector<uint8_t>& input) {
+  auto r = std::make_shared<GpuExchange>();
+  r->device = fixture.execution.context().device;
+  r->views = views;
+  r->staging = vgf_example::allocate_io(fixture.execution, 1, 2);
+  for (size_t i = 0; i < 3; ++i) {
+    const auto& a = r->staging.bindings[i].allocation;
+    auto* data = static_cast<uint8_t*>(a.mapped_base) + a.memory_offset;
+    if (i == 0)
+      std::memcpy(data, input.data(), input.size());
+    else
+      std::memset(data, 0xa5, a.buffer_bytes);
+    VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};
+    range.memory = a.memory;
+    range.size = VK_WHOLE_SIZE;
+    require(
+        vkFlushMappedMemoryRanges(r->device, 1, &range) == VK_SUCCESS,
+        "Staging flush failed");
+  }
+  VkCommandPoolCreateInfo pool{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
+  pool.queueFamilyIndex = fixture.execution.context().queue_family_index;
+  require(
+      vkCreateCommandPool(r->device, &pool, nullptr, &r->pool) == VK_SUCCESS,
+      "Exchange pool failed");
+  VkCommandBufferAllocateInfo allocation{
+      VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
+  allocation.commandPool = r->pool;
+  allocation.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
+  allocation.commandBufferCount = 2;
+  require(
+      vkAllocateCommandBuffers(r->device, &allocation, r->commands.data()) ==
+          VK_SUCCESS,
+      "Exchange command allocation failed");
+  for (size_t stage = 0; stage < 2; ++stage) {
+    auto command = r->commands[stage];
+    VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
+    begin.flags = VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT;
+    require(
+        vkBeginCommandBuffer(command, &begin) == VK_SUCCESS,
+        "Exchange begin failed");
+    gpu_barrier(
+        command,
+        VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT | VK_PIPELINE_STAGE_2_HOST_BIT,
+        VK_ACCESS_2_MEMORY_WRITE_BIT | VK_ACCESS_2_HOST_WRITE_BIT,
+        VK_PIPELINE_STAGE_2_TRANSFER_BIT,
+        VK_ACCESS_2_TRANSFER_READ_BIT | VK_ACCESS_2_TRANSFER_WRITE_BIT);
+    for (size_t i = stage ? 1 : 0; i < (stage ? 3u : 1u); ++i) {
+      VkBufferCopy copy{0, 0, views.bindings[i].resource.bytes};
+      const auto shared = views.bindings[i].resource.buffer;
+      const auto staging = r->staging.bindings[i].allocation.buffer;
+      vkCmdCopyBuffer(
+          command,
+          stage ? shared : staging,
+          stage ? staging : shared,
+          1,
+          &copy);
+    }
+    gpu_barrier(
+        command,
+        VK_PIPELINE_STAGE_2_TRANSFER_BIT,
+        VK_ACCESS_2_TRANSFER_WRITE_BIT,
+        stage ? VK_PIPELINE_STAGE_2_HOST_BIT
+              : VK_PIPELINE_STAGE_2_ALL_COMMANDS_BIT,
+        stage ? VK_ACCESS_2_HOST_READ_BIT : VK_ACCESS_2_MEMORY_READ_BIT);
+    require(vkEndCommandBuffer(command) == VK_SUCCESS, "Exchange end failed");
+  }
+  return r;
+}
+static void verify_exchange(
+    const GpuExchange& exchange,
+    const std::vector<std::vector<uint8_t>>& expected) {
+  for (size_t i = 0; i < expected.size(); ++i) {
+    const auto& a = exchange.staging.bindings[i + 1].allocation;
+    VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};
+    range.memory = a.memory;
+    range.size = VK_WHOLE_SIZE;
+    require(
+        vkInvalidateMappedMemoryRanges(exchange.device, 1, &range) ==
+            VK_SUCCESS,
+        "Consumer invalidate failed");
+    require(
+        std::memcmp(
+            static_cast<uint8_t*>(a.mapped_base) + a.memory_offset,
+            expected[i].data(),
+            expected[i].size()) == 0,
+        "GPU producer/consumer mismatch");
+  }
+}
+
+static void external_test(
+    const char* model,
+    const std::vector<uint8_t>& input,
+    const std::vector<std::vector<uint8_t>>& expected,
+    int cycles,
+    bool registered_mode = false) {
+  constexpr const char* name = "nss-qualification";
+  auto state = std::make_shared<vgf_example::RegisteredAllocations>();
+  vgf_example::RegistrationGuard guard{name};
+  if (registered_mode) {
+    require(
+        vgf::register_external_io(name, vgf_example::nss_registration(state)) ==
+            Error::Ok,
+        "Cannot register provider");
+    for (size_t fault = 1; fault <= 4; ++fault) {
+      state->calls = 0;
+      state->fail_call = fault <= 3 ? fault : 0;
+      state->misalign_call = fault == 4 ? 2 : 0;
+      bool failed = false;
+      try {
+        auto partial = load(model, input, name, state.get());
+      } catch (const std::runtime_error&) {
+        failed = true;
+      }
+      require(
+          failed && state->calls == (fault <= 3 ? fault : 2),
+          "Failed-load injection not reached");
+      state->allocations = {};
+      for (const auto& owner : state->owners)
+        require(owner.expired(), "Failed load leaked an allocation");
+      require(
+          vgf::unregister_external_io(name) == Error::Ok,
+          "Failed load retained claim");
+      require(
+          vgf::register_external_io(
+              name, vgf_example::nss_registration(state)) == Error::Ok,
+          "Cannot reuse failed registration");
+      std::printf(
+          "REGISTERED_FAILURE_PASS fault=%zu cleanup=1 claim_released=1\n",
+          fault);
+    }
+    state->fail_call = state->misalign_call = 0;
+  }
+  for (int cycle = 0; cycle < cycles; ++cycle) {
+    auto f = load(
+        model,
+        input,
+        registered_mode ? name : nullptr,
+        registered_mode ? state.get() : nullptr,
+        registered_mode ? &expected : nullptr);
+    if (registered_mode) {
+      require(
+          vgf::unregister_external_io(name) == Error::InvalidState,
+          "Live registration removed");
+      const auto calls = state->calls;
+      bool failed = false;
+      try {
+        auto duplicate = load(model, input, name, state.get());
+      } catch (const std::runtime_error&) {
+        failed = true;
+      }
+      require(
+          failed && state->calls == calls,
+          "Second delegate claimed live registration");
+      const auto stats = f.execution.allocation_stats();
+      require(
+          stats.owned_boundary_allocations == 0 &&
+              stats.owned_boundary_bytes == 0 &&
+              stats.application_boundary_bindings == 3,
+          "Redundant owned allocation");
+    }
+    std::vector<uint8_t> poison(input.size(), 0);
+    if (!registered_mode)
+      require(
+          f.execution.write_input(0, poison.data(), poison.size()) == Error::Ok,
+          "Cannot poison original input");
+    vgf::VgfExternalIOBindingSetRequest imports;
+    if (registered_mode) {
+      imports.expected_device = f.execution.context().device;
+      imports.expected_queue_family_index =
+          f.execution.context().queue_family_index;
+      const auto registration = vgf_example::nss_registration(state);
+      for (size_t i = 0; i < 3; ++i)
+        imports.bindings.push_back(
+            {registration.bindings[i], state->allocations[i]});
+      state->allocations = {};
+    } else {
+      imports = vgf_example::allocate_io(f.execution, 1, 2);
+    }
+    if (!registered_mode) {
+      auto bad = imports;
+      bad.bindings[0].allocation.memory_offset += 1;
+      require(
+          f.execution.bind_external_io(bad) == Error::InvalidArgument,
+          "Misaligned allocation accepted");
+      bad.bindings.clear();
+      require(
+          f.execution.bind_external_io(imports) == Error::Ok,
+          "External bind failed");
+    }
+    vgf::VgfIOBindingSetRequest request;
+    request.expected_device = imports.expected_device;
+    request.expected_queue_family_index = imports.expected_queue_family_index;
+    for (const auto& b : imports.bindings)
+      request.bindings.push_back(b.binding);
+    auto views = f.execution.acquire_io_bindings(request);
+    require(views.ok(), "External views unavailable");
+    for (size_t i = 0; i < views->bindings.size(); ++i) {
+      const auto& v = views->bindings[i].resource;
+      const auto& a = imports.bindings[i].allocation;
+      require(
+          v.buffer == a.buffer && v.memory == a.memory &&
+              v.memory_offset == a.memory_offset &&
+              v.mapped ==
+                  static_cast<uint8_t*>(a.mapped_base) + a.memory_offset,
+          "External binding silently substituted resources");
+    }
+    for (auto& binding : views->bindings) {
+      auto& v = binding.resource;
+      std::memset(v.mapped, 0xa5, v.bytes);
+      if (!v.coherent) {
+        VkMappedMemoryRange flush{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};
+        flush.memory = v.memory;
+        flush.size = VK_WHOLE_SIZE;
+        require(
+            vkFlushMappedMemoryRanges(request.expected_device, 1, &flush) ==
+                VK_SUCCESS,
+            "Poison flush failed");
+      }
+    }
+    auto& in = views->bindings[0].resource;
+    require(in.bytes == input.size(), "External input size mismatch");
+    std::memcpy(in.mapped, input.data(), input.size());
+    VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE};
+    range.memory = in.memory;
+    range.size = VK_WHOLE_SIZE;
+    if (!in.coherent)
+      require(
+          vkFlushMappedMemoryRanges(request.expected_device, 1, &range) ==
+              VK_SUCCESS,
+          "Flush failed");
+    // Hold one allocation independently to test survival after graph
+    // retirement.
+    auto survivor = imports.bindings[0].allocation.owner;
+    std::weak_ptr<void> weak_input = survivor;
+    std::weak_ptr<void> weak_output = imports.bindings[1].allocation.owner;
+    std::weak_ptr<void> weak_graph = f.execution.retain_context();
+    imports.bindings.clear();
+    std::shared_ptr<GpuExchange> exchange;
+    auto submission = ::request(f);
+    if (registered_mode) {
+      exchange = make_exchange(f, views.get(), input);
+      // The producer must restore the real input; CPU input is deliberately
+      // wrong.
+      std::memset(in.mapped, 0x5a, in.bytes);
+      if (!in.coherent)
+        require(
+            vkFlushMappedMemoryRanges(request.expected_device, 1, &range) ==
+                VK_SUCCESS,
+            "Input poison flush failed");
+      submission.producer = exchange->commands[0];
+      submission.consumer = exchange->commands[1];
+      submission.resources = exchange;
+    }
+    auto token = f.execution.enqueue(submission);
+    submission.resources.reset();
+    require(token.ok(), "External enqueue failed");
+    f.execution = {};
+    require(
+        !weak_graph.expired() && !weak_output.expired(),
+        "Premature external retirement");
+    wait(token.get());
+    token->reset();
+    for (size_t i = 0; i < expected.size(); ++i) {
+      const auto& v = views->bindings[i + 1].resource;
+      range.memory = v.memory;
+      if (!v.coherent)
+        require(
+            vkInvalidateMappedMemoryRanges(
+                request.expected_device, 1, &range) == VK_SUCCESS,
+            "Invalidate failed");
+      require(
+          v.bytes == expected[i].size() &&
+              std::memcmp(v.mapped, expected[i].data(), v.bytes) == 0,
+          "External graph output mismatch");
+    }
+    if (exchange) {
+      verify_exchange(*exchange, expected);
+      exchange.reset();
+      std::printf(
+          "GPU_EXCHANGE_PASS cycle=%d producer_restored_input=1 consumer_outputs=2\n",
+          cycle);
+    }
+    views->bindings.clear();
+    require(
+        weak_graph.expired() && weak_output.expired() && !weak_input.expired(),
+        "External ownership cycle or leak");
+    survivor.reset();
+    require(weak_input.expired(), "Application allocation leaked");
+    if (registered_mode) {
+      require(
+          vgf::unregister_external_io(name) == Error::Ok,
+          "Retired claim not released");
+      require(
+          vgf::register_external_io(
+              name, vgf_example::nss_registration(state)) == Error::Ok,
+          "Cannot register after retirement");
+      std::printf(
+          "REGISTERED_PASS cycle=%d owned_boundary_allocations=0 app_bindings=3 exact_outputs=2\n",
+          cycle);
+    }
+    std::printf(
+        "EXTERNAL_PASS cycle=%d nonzero_offsets=1 exact_outputs=2 graph_retired_before_last_allocation=1\n",
+        cycle);
+  }
+}
+
+// Synthetic independent CPU work, explicitly not rendering or neural compute.
+// Volatile input reads and recorded checksum prevent dead-code elimination.
+static uint32_t
+cpu_task(const volatile uint32_t* data, size_t steps, uint32_t seed) {
+  uint32_t value = seed;
+  for (size_t i = 0; i < steps; ++i) {
+    value ^= data[i & 255];
+    value ^= value << 13;
+    value ^= value >> 17;
+    value ^= value << 5;
+  }
+  return value;
+}
+int main(int argc, char** argv) {
+  try {
+    if (argc == 2 && std::string(argv[1]) == "layers") {
+      require(volkInitialize() == VK_SUCCESS, "Vulkan loader unavailable");
+      uint32_t count = 0;
+      require(
+          vkEnumerateInstanceLayerProperties(&count, nullptr) == VK_SUCCESS,
+          "Layer enumeration failed");
+      std::vector<VkLayerProperties> layers(count);
+      require(
+          vkEnumerateInstanceLayerProperties(&count, layers.data()) ==
+              VK_SUCCESS,
+          "Layer enumeration failed");
+      bool found = false;
+      for (const auto& layer : layers) {
+        std::printf("LAYER %s %u\n", layer.layerName, layer.specVersion);
+        found |= std::string(layer.layerName) == "VK_LAYER_KHRONOS_validation";
+      }
+      std::printf(
+          "validation_layer_discovered=%s; enumeration only, not activation\n",
+          found ? "true" : "false");
+      return found ? 0 : 2;
+    }
+    require(
+        argc == 7,
+        "Usage: runner serial|overlap|paired|dependencies|retirement|external|registered MODEL INPUT OUTPUT_PREFIX ITERATIONS CPU_STEPS");
+    const std::string mode = argv[1];
+    require(
+        mode == "serial" || mode == "overlap" || mode == "paired" ||
+            mode == "dependencies" || mode == "retirement" ||
+            mode == "external" || mode == "registered",
+        "Invalid mode");
+    const int iterations = std::stoi(argv[5]);
+    const size_t steps = std::stoull(argv[6]);
+    require(
+        iterations > 0 && iterations <= 10000 && steps <= 10000000,
+        "Invalid test size");
+    runtime_init();
+    shared_vk::SharedVulkanRuntimeConfig config;
+    config.device_name = "nss-tests";
+    config.device_mode = shared_vk::SharedDeviceMode::kCreateOnly;
+    auto device = vgf::resolve_vgf_shared_device(config);
+    require(device.ok(), "Shared VGF device creation failed");
+    SharedRegistration registration{device.get()};
+
+    std::ifstream input_file(argv[3], std::ios::binary | std::ios::ate);
+    require(bool(input_file), "Missing input");
+    const auto bytes = input_file.tellg();
+    require(bytes > 0 && bytes < 64 * 1024 * 1024, "Invalid input size");
+    std::vector<uint8_t> input(size_t(bytes), 0);
+    input_file.seekg(0);
+    require(
+        bool(input_file.read(reinterpret_cast<char*>(input.data()), bytes)),
+        "Input read failed");
+    auto a = load(argv[2], input);
+    if (mode == "registered") {
+      const auto stats = a.execution.allocation_stats();
+      require(
+          stats.owned_boundary_allocations == 3 &&
+              stats.owned_boundary_bytes > 0 &&
+              stats.application_boundary_bindings == 0,
+          "Owned allocation control failed");
+      std::printf(
+          "OWNED_CONTROL_PASS boundary_allocations=%zu boundary_bytes=%zu\n",
+          stats.owned_boundary_allocations,
+          stats.owned_boundary_bytes);
+    }
+    binding_test(a, input);
+    auto baseline_request = request(a);
+    {
+      auto c = a.execution.enqueue(baseline_request);
+      require(c.ok(), "Baseline enqueue failed");
+      wait(c.get());
+    }
+    auto expected = read(a);
+    if (const char* cpu_env = std::getenv("NSS_QUAL_CPU")) {
+      const int cpu = std::stoi(cpu_env);
+      require(cpu >= 0 && cpu < CPU_SETSIZE, "Invalid CPU index");
+      cpu_set_t allowed;
+      CPU_ZERO(&allowed);
+      require(
+          sched_getaffinity(0, sizeof(allowed), &allowed) == 0 &&
+              CPU_ISSET(cpu, &allowed),
+          "CPU outside allowed affinity");
+      cpu_set_t chosen;
+      CPU_ZERO(&chosen);
+      CPU_SET(cpu, &chosen);
+      require(
+          sched_setaffinity(0, sizeof(chosen), &chosen) == 0,
+          "Cannot pin qualification thread");
+      std::fprintf(
+          stderr, "QUAL_CPU_AFFINITY=%d; frequency policy unchanged\n", cpu);
+    }
+
+    std::array<uint32_t, 256> cpu_data;
+    for (size_t i = 0; i < cpu_data.size(); ++i)
+      cpu_data[i] = uint32_t(i * 2654435761u);
+    std::vector<std::string> rows;
+    rows.reserve(iterations * (mode == "paired" ? 2 : 1));
+    if (mode == "external" || mode == "registered") {
+      a.execution = {};
+      external_test(argv[2], input, expected, iterations, mode == "registered");
+    } else if (mode == "retirement") {
+      a.execution = {};
+      retire_test(argv[2], input, expected, iterations);
+    } else if (mode == "dependencies") {
+      auto b = load(argv[2], input);
+      require(
+          a.execution.context().device == b.execution.context().device,
+          "Graphs must share one device");
+      auto resources = std::make_shared<Semaphores>();
+      resources->device = a.execution.context().device;
+      resources->owner_a = a.execution.retain_context();
+      resources->owner_b = b.execution.retain_context();
+      VkSemaphoreCreateInfo info{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
+      require(
+          vkCreateSemaphore(
+              resources->device, &info, nullptr, &resources->forward) ==
+              VK_SUCCESS,
+          "Semaphore create failed");
+      require(
+          vkCreateSemaphore(
+              resources->device, &info, nullptr, &resources->backward) ==
+              VK_SUCCESS,
+          "Semaphore create failed");
+      for (int i = 0; i < iterations; ++i) {
+        auto ra = request(a);
+        auto rb = request(b);
+        ra.resources = rb.resources = resources;
+        if (i)
+          ra.waits.push_back(
+              {resources->backward, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT});
+        ra.signals.push_back(resources->forward);
+        rb.waits.push_back(
+            {resources->forward, VK_PIPELINE_STAGE_ALL_COMMANDS_BIT});
+        rb.signals.push_back(resources->backward);
+        const auto start = Clock::now();
+        auto ca = a.execution.enqueue(ra);
+        require(ca.ok(), "A enqueue failed");
+        auto cb = b.execution.enqueue(rb);
+        require(cb.ok(), "B enqueue while A pending failed");
+        const auto queued = Clock::now();
+        wait(cb.get());
+        require(
+            ca->poll() == VK_SUCCESS,
+            "B completion did not imply A completion");
+        const auto end = Clock::now();
+        ca->reset();
+        cb->reset();
+        require(
+            read(a) == expected && read(b) == expected,
+            "Dependency output parity failed");
+        rows.push_back(
+            std::to_string(i) + ",dependencies," +
+            std::to_string(ms(start, queued)) + ",0," +
+            std::to_string(ms(queued, end)) + "," +
+            std::to_string(ms(start, end)) + ",0");
+      }
+    } else {
+      for (int i = -20; i < iterations; ++i) {
+        for (int slot = 0; slot < (mode == "paired" ? 2 : 1); ++slot) {
+          const bool overlap = mode == "paired" ? ((slot == 0) == (i % 2 == 0))
+                                                : mode == "overlap";
+          const std::string schedule = overlap ? "overlap" : "serial";
+          const auto start = Clock::now();
+          auto c = a.execution.enqueue(baseline_request);
+          require(c.ok(), "Enqueue failed");
+          const auto queued = Clock::now();
+          double wait_ms = 0;
+          if (!overlap) {
+            const auto t = Clock::now();
+            wait(c.get());
+            wait_ms += ms(t, Clock::now());
+          }
+          const auto cpu_start = Clock::now();
+          const auto checksum =
+              cpu_task(cpu_data.data(), steps, uint32_t(i + 21));
+          const auto cpu_end = Clock::now();
+          if (overlap) {
+            const auto t = Clock::now();
+            wait(c.get());
+            wait_ms += ms(t, Clock::now());
+          }
+          const auto end = Clock::now();
+          c->reset();
+          if (i >= 0)
+            rows.push_back(
+                std::to_string(i) + "," + schedule + "," +
+                std::to_string(ms(start, queued)) + "," +
+                std::to_string(ms(cpu_start, cpu_end)) + "," +
+                std::to_string(wait_ms) + "," + std::to_string(ms(start, end)) +
+                "," + std::to_string(checksum));
+        }
+      }
+    }
+    if (mode != "retirement" && mode != "external" && mode != "registered")
+      require(read(a) == expected, "Final output parity failed");
+    std::ofstream csv(std::string(argv[4]) + ".csv");
+    csv << "iteration,mode,enqueue_ms,cpu_work_ms,wait_ms,total_ms,checksum\n";
+    for (const auto& row : rows)
+      csv << row << '\n';
+    require(bool(csv), "CSV write failed");
+    for (size_t i = 0; i < expected.size(); ++i) {
+      std::ofstream f(
+          std::string(argv[4]) + "-output-" + std::to_string(i) + ".bin",
+          std::ios::binary);
+      require(
+          bool(f.write(
+              reinterpret_cast<const char*>(expected[i].data()),
+              expected[i].size())),
+          "Output write failed");
+    }
+    std::printf(
+        "PASS %s iterations=%d cpu_steps=%zu; neural parity exact; synthetic test, no renderer\n",
+        mode.c_str(),
+        iterations,
+        steps);
+    return 0;
+  } catch (const std::exception& e) {
+    std::fprintf(stderr, "FAIL: %s\n", e.what());
+    return 1;
+  }
+}
diff --git a/examples/arm/vgf_async/runner.cpp b/examples/arm/vgf_async/runner.cpp
new file mode 100644
index 0000000..c7727dd
--- /dev/null
+++ b/examples/arm/vgf_async/runner.cpp
@@ -0,0 +1,227 @@
+/*
+ * Copyright 2026 Arm Limited and/or its affiliates.
+ * This source code is licensed under the BSD-style license found in the
+ * LICENSE file in the root directory of this source tree.
+ */
+#include <executorch/backends/arm/runtime/VGFBoundaryIO.h>
+#include <executorch/backends/arm/runtime/VGFPreparedExecution.h>
+#include <executorch/extension/data_loader/file_data_loader.h>
+#include <executorch/runtime/executor/program.h>
+#include <executorch/runtime/platform/runtime.h>
+#ifndef VGF_ASYNC_INSPECT_ONLY
+#include <executorch/extension/tensor/tensor_ptr.h>
+#endif
+#include <algorithm>
+#include <array>
+#include <chrono>
+#include <cstdio>
+#include <cstring>
+#include <fstream>
+#include <limits>
+#include <stdexcept>
+#include <string>
+
+using namespace executorch::runtime;
+namespace ext = executorch::extension;
+namespace vgf = executorch::backends::vgf;
+using Clock = std::chrono::steady_clock;
+
+static void require(bool ok, const char* message) {
+  if (!ok)
+    throw std::runtime_error(message);
+}
+
+struct Storage {
+  // Destruction order: manager/allocators/storage -> Program -> loader.
+  std::unique_ptr<ext::FileDataLoader> loader;
+  std::unique_ptr<Program> program;
+#ifndef VGF_ASYNC_INSPECT_ONLY
+  ext::TensorPtr input_tensor;
+#endif
+  std::vector<uint8_t> arena;
+  std::unique_ptr<MemoryAllocator> allocator;
+  std::vector<std::vector<uint8_t>> planned_storage;
+  std::vector<Span<uint8_t>> spans;
+  std::unique_ptr<HierarchicalAllocator> planned;
+  std::unique_ptr<MemoryManager> manager;
+};
+
+int main(int argc, char** argv) {
+  try {
+    require(
+        argc >= 3,
+        "Usage: runner inspect MODEL | runner sync|async MODEL INPUT OUTPUT_PREFIX ITERATIONS");
+    runtime_init();
+    auto storage = std::make_shared<Storage>();
+    auto loader = ext::FileDataLoader::from(argv[2]);
+    require(loader.ok(), "Cannot open PTE");
+    storage->loader =
+        std::make_unique<ext::FileDataLoader>(std::move(loader.get()));
+    auto program = Program::load(storage->loader.get());
+    require(program.ok(), "Cannot load PTE");
+    storage->program = std::make_unique<Program>(std::move(program.get()));
+    auto meta = storage->program->method_meta("forward");
+    require(meta.ok(), "No forward method");
+    const bool eligible = meta->is_direct_static_delegate("VgfBackend");
+    std::printf(
+        "direct_static_vgf=%s inputs=%zu outputs=%zu instructions=%zu\n",
+        eligible ? "true" : "false",
+        meta->num_inputs(),
+        meta->num_outputs(),
+        meta->num_instructions());
+    if (std::string(argv[1]) == "inspect")
+      return eligible ? 0 : 2;
+#ifdef VGF_ASYNC_INSPECT_ONLY
+    throw std::runtime_error("This host binary inspects metadata only");
+#else
+    require(argc == 6, "Expected mode MODEL INPUT OUTPUT_PREFIX ITERATIONS");
+    const std::string mode = argv[1];
+    require(mode == "sync" || mode == "async", "Mode must be sync or async");
+    require(
+        eligible && meta->num_inputs() == 1,
+        "Expected one-input direct static VGF method");
+    const int iterations = std::stoi(argv[5]);
+    require(iterations > 0 && iterations <= 10000, "Invalid iteration count");
+    auto input_info = meta->input_tensor_meta(0);
+    require(input_info.ok(), "Input must be a tensor");
+    std::vector<uint8_t> input(input_info->nbytes());
+    std::ifstream input_file(argv[3], std::ios::binary);
+    require(
+        static_cast<bool>(input_file.read(
+            reinterpret_cast<char*>(input.data()), input.size())),
+        "Input file too short");
+    require(
+        input_file.peek() == std::ifstream::traits_type::eof(),
+        "Input file too long");
+    storage->arena.resize(16 * 1024 * 1024);
+    storage->allocator = std::make_unique<MemoryAllocator>(
+        storage->arena.size(), storage->arena.data());
+    storage->planned_storage.reserve(meta->num_memory_planned_buffers());
+    for (size_t i = 0; i < meta->num_memory_planned_buffers(); ++i) {
+      auto bytes = meta->memory_planned_buffer_size(i);
+      require(bytes.ok(), "Cannot inspect planned buffers");
+      storage->planned_storage.emplace_back(bytes.get());
+      auto& buffer = storage->planned_storage.back();
+      storage->spans.emplace_back(buffer.data(), buffer.size());
+    }
+    storage->planned = std::make_unique<HierarchicalAllocator>(
+        Span<Span<uint8_t>>(storage->spans.data(), storage->spans.size()));
+    storage->manager = std::make_unique<MemoryManager>(
+        storage->allocator.get(), storage->planned.get());
+    auto loaded =
+        storage->program->load_method("forward", storage->manager.get());
+    require(loaded.ok(), "Method load failed");
+    auto method = std::make_unique<Method>(std::move(loaded.get()));
+    std::vector<std::vector<uint8_t>> outputs;
+    for (size_t i = 0; i < meta->num_outputs(); ++i) {
+      auto info = meta->output_tensor_meta(i);
+      require(info.ok(), "Output must be a tensor");
+      outputs.emplace_back(info->nbytes());
+    }
+    vgf::VgfPreparedExecution prepared;
+    if (mode == "async") {
+      vgf::VgfPreparedMethodResources resources;
+      resources.backing_owner = storage;
+      resources.method = std::move(method);
+      auto result = vgf::prepare_vgf_method(std::move(resources));
+      require(result.ok(), "Preparing VGF lease failed");
+      prepared = std::move(result.get());
+      require(
+          prepared.write_input(0, input.data(), input.size()) == Error::Ok,
+          "Input upload failed");
+    } else {
+      vgf::VgfMappedBoundaryBuffer mapping;
+      require(
+          vgf::get_vgf_mapped_boundary_buffer(
+              storage->allocator.get(), true, 0, &mapping) == Error::Ok,
+          "Mapped input unavailable");
+      require(mapping.logical_nbytes == input.size(), "Input byte mismatch");
+      std::memcpy(mapping.data, input.data(), input.size());
+      const auto sizes = input_info->sizes();
+      const auto order = input_info->dim_order();
+      storage->input_tensor = ext::make_tensor_ptr(
+          {sizes.begin(), sizes.end()},
+          mapping.data,
+          {order.begin(), order.end()},
+          {},
+          input_info->scalar_type());
+      require(
+          method->set_input(EValue(*storage->input_tensor), 0) == Error::Ok,
+          "Binding input failed");
+      for (size_t i = 0; i < outputs.size(); ++i) {
+        require(
+            vgf::get_vgf_mapped_boundary_buffer(
+                storage->allocator.get(), false, i, &mapping) == Error::Ok,
+            "Mapped output unavailable");
+        require(
+            method->set_output_data_ptr(
+                mapping.data, mapping.logical_nbytes, i) == Error::Ok,
+            "Binding output failed");
+      }
+    }
+    vgf::VgfPreparedSubmit request;
+    const auto context = prepared.context();
+    request.expected_device = context.device;
+    request.expected_queue_family_index = context.queue_family_index;
+    std::vector<std::array<double, 3>> elapsed;
+    elapsed.reserve(iterations);
+    for (int i = -20; i < iterations; ++i) {
+      const auto begin = Clock::now();
+      auto submitted = begin;
+      if (mode == "async") {
+        auto completion = prepared.enqueue(request);
+        require(completion.ok(), "Enqueue failed");
+        submitted = Clock::now();
+        require(
+            completion->wait(std::numeric_limits<uint64_t>::max()) ==
+                VK_SUCCESS,
+            "Completion failed");
+      } else {
+        require(method->execute() == Error::Ok, "Synchronous execute failed");
+      }
+      const auto end = Clock::now();
+      const auto us = [](auto a, auto b) {
+        return std::chrono::duration<double, std::micro>(b - a).count();
+      };
+      if (i >= 0)
+        elapsed.push_back(
+            {us(begin, submitted), us(submitted, end), us(begin, end)});
+    }
+    std::ofstream samples(std::string(argv[4]) + ".csv");
+    samples << "iteration,mode,enqueue_us,completion_us,total_us\n";
+    for (size_t i = 0; i < elapsed.size(); ++i) {
+      samples << i << ',' << mode << ',' << elapsed[i][0] << ','
+              << elapsed[i][1] << ',' << elapsed[i][2] << '\n';
+    }
+    require(static_cast<bool>(samples), "Writing samples failed");
+    for (size_t i = 0; i < outputs.size(); ++i) {
+      if (mode == "async") {
+        require(
+            prepared.read_output(i, outputs[i].data(), outputs[i].size()) ==
+                Error::Ok,
+            "Output readback failed");
+      } else {
+        std::memcpy(
+            outputs[i].data(),
+            method->get_output(i).toTensor().const_data_ptr(),
+            outputs[i].size());
+      }
+      std::ofstream output(
+          std::string(argv[4]) + "-output-" + std::to_string(i) + ".bin",
+          std::ios::binary);
+      require(
+          static_cast<bool>(output.write(
+              reinterpret_cast<const char*>(outputs[i].data()),
+              outputs[i].size())),
+          "Writing output failed");
+    }
+    std::printf(
+        "PASS %s fixed-input smoke; no shaders, rendering or overlap measurement\n",
+        mode.c_str());
+    return 0;
+#endif
+  } catch (const std::exception& error) {
+    std::fprintf(stderr, "FAIL: %s\n", error.what());
+    return 1;
+  }
+}
diff --git a/runtime/executor/method.h b/runtime/executor/method.h
index 9432e2c..b001c93 100644
--- a/runtime/executor/method.h
+++ b/runtime/executor/method.h
@@ -278,6 +278,12 @@ class Method final {
    */
   MethodMeta method_meta() const;

+  /** Read-only identity for backend resource lookup; storage remains
+   * caller-owned. */
+  ET_EXPERIMENTAL const MemoryAllocator* method_allocator() const {
+    return memory_manager_ ? memory_manager_->method_allocator() : nullptr;
+  }
+
   /**
    * Returns the number of inputs the Method expects.
    */
diff --git a/runtime/executor/method_meta.cpp b/runtime/executor/method_meta.cpp
index 400dfda..db71984 100644
--- a/runtime/executor/method_meta.cpp
+++ b/runtime/executor/method_meta.cpp
@@ -548,6 +548,41 @@ Result<const char*> MethodMeta::get_backend_name(size_t index) const {
   return delegate->id()->c_str();
 }

+bool MethodMeta::is_direct_static_delegate(const char* backend_name) const {
+  if (!backend_name || num_backends() != 1 || !uses_backend(backend_name))
+    return false;
+  const auto chains = s_plan_->chains();
+  if (!chains || chains->size() != 1)
+    return false;
+  const auto chain = chains->Get(0);
+  if (!chain || !chain->instructions() || chain->instructions()->size() != 1)
+    return false;
+  const auto instruction = chain->instructions()->Get(0);
+  const auto call =
+      instruction ? instruction->instr_args_as_DelegateCall() : nullptr;
+  const auto inputs = s_plan_->inputs();
+  const auto outputs = s_plan_->outputs();
+  const auto values = s_plan_->values();
+  if (!call || call->delegate_index() != 0 || !call->args() || !inputs ||
+      !outputs || !values ||
+      call->args()->size() != inputs->size() + outputs->size())
+    return false;
+  for (size_t i = 0; i < call->args()->size(); ++i) {
+    const auto index =
+        i < inputs->size() ? inputs->Get(i) : outputs->Get(i - inputs->size());
+    if (index < 0 || static_cast<size_t>(index) >= values->size() ||
+        call->args()->Get(i) != index)
+      return false;
+    const auto value = values->Get(index);
+    const auto tensor = value ? value->val_as_Tensor() : nullptr;
+    if (!tensor ||
+        tensor->shape_dynamism() !=
+            executorch_flatbuffer::TensorShapeDynamism::STATIC)
+      return false;
+  }
+  return true;
+}
+
 size_t MethodMeta::num_instructions() const {
   const auto chains = s_plan_->chains();
   if (chains == nullptr) {
diff --git a/runtime/executor/method_meta.h b/runtime/executor/method_meta.h
index e61e219..b3bdfe0 100644
--- a/runtime/executor/method_meta.h
+++ b/runtime/executor/method_meta.h
@@ -301,6 +301,11 @@ class MethodMeta final {
    */
   ET_EXPERIMENTAL size_t num_instructions() const;

+  /** One delegate call with static tensor arguments exactly matching method IO.
+   */
+  ET_EXPERIMENTAL bool is_direct_static_delegate(
+      const char* backend_name) const;
+
   /**
    * DEPRECATED: Use num_memory_planned_buffers() instead.
    */
```

</details>

<details>
<summary><code>LICENSE</code></summary>

```text

                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
```

</details>

<details>
<summary><code>LICENSE-ExecuTorch</code></summary>

```text
BSD License

For "ExecuTorch" software

Copyright (c) Meta Platforms, Inc. and affiliates.
Copyright 2023 Arm Limited and/or its affiliates.
Copyright (c) Qualcomm Innovation Center, Inc.
Copyright (c) 2023 Apple Inc.
Copyright (c) 2024 MediaTek Inc.
Copyright 2023 NXP
Copyright (c) 2025 Samsung Electronics Co. LTD
Copyright (c) Intel Corporation

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

 * Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

 * Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

 * Neither the name Meta nor the names of its contributors may be used to
   endorse or promote products derived from this software without specific
   prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

</details>

<details>
<summary><code>LICENSE-FlatBuffers</code></summary>

```text

                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
```

</details>

<details>
<summary><code>LICENSE-VGF</code></summary>

```text
Apache License
Version 2.0, January 2004
http://www.apache.org/licenses/

TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

1. Definitions.

"License" shall mean the terms and conditions for use, reproduction, and distribution as defined by Sections 1 through 9 of this document.

"Licensor" shall mean the copyright owner or entity authorized by the copyright owner that is granting the License.

"Legal Entity" shall mean the union of the acting entity and all other entities that control, are controlled by, or are under common control with that entity. For the purposes of this definition, "control" means (i) the power, direct or indirect, to cause the direction or management of such entity, whether by contract or otherwise, or (ii) ownership of fifty percent (50%) or more of the outstanding shares, or (iii) beneficial ownership of such entity.

"You" (or "Your") shall mean an individual or Legal Entity exercising permissions granted by this License.

"Source" form shall mean the preferred form for making modifications, including but not limited to software source code, documentation source, and configuration files.

"Object" form shall mean any form resulting from mechanical transformation or translation of a Source form, including but not limited to compiled object code, generated documentation, and conversions to other media types.

"Work" shall mean the work of authorship, whether in Source or Object form, made available under the License, as indicated by a copyright notice that is included in or attached to the work (an example is provided in the Appendix below).

"Derivative Works" shall mean any work, whether in Source or Object form, that is based on (or derived from) the Work and for which the editorial revisions, annotations, elaborations, or other modifications represent, as a whole, an original work of authorship. For the purposes of this License, Derivative Works shall not include works that remain separable from, or merely link (or bind by name) to the interfaces of, the Work and Derivative Works thereof.

"Contribution" shall mean any work of authorship, including the original version of the Work and any modifications or additions to that Work or Derivative Works thereof, that is intentionally submitted to Licensor for inclusion in the Work by the copyright owner or by an individual or Legal Entity authorized to submit on behalf of the copyright owner. For the purposes of this definition, "submitted" means any form of electronic, verbal, or written communication sent to the Licensor or its representatives, including but not limited to communication on electronic mailing lists, source code control systems, and issue tracking systems that are managed by, or on behalf of, the Licensor for the purpose of discussing and improving the Work, but excluding communication that is conspicuously marked or otherwise designated in writing by the copyright owner as "Not a Contribution."

"Contributor" shall mean Licensor and any individual or Legal Entity on behalf of whom a Contribution has been received by Licensor and subsequently incorporated within the Work.

2. Grant of Copyright License. Subject to the terms and conditions of this License, each Contributor hereby grants to You a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable copyright license to reproduce, prepare Derivative Works of, publicly display, publicly perform, sublicense, and distribute the Work and such Derivative Works in Source or Object form.

3. Grant of Patent License. Subject to the terms and conditions of this License, each Contributor hereby grants to You a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable (except as stated in this section) patent license to make, have made, use, offer to sell, sell, import, and otherwise transfer the Work, where such license applies only to those patent claims licensable by such Contributor that are necessarily infringed by their Contribution(s) alone or by combination of their Contribution(s) with the Work to which such Contribution(s) was submitted. If You institute patent litigation against any entity (including a cross-claim or counterclaim in a lawsuit) alleging that the Work or a Contribution incorporated within the Work constitutes direct or contributory patent infringement, then any patent licenses granted to You under this License for that Work shall terminate as of the date such litigation is filed.

4. Redistribution. You may reproduce and distribute copies of the Work or Derivative Works thereof in any medium, with or without modifications, and in Source or Object form, provided that You meet the following conditions:

     (a) You must give any other recipients of the Work or Derivative Works a copy of this License; and

     (b) You must cause any modified files to carry prominent notices stating that You changed the files; and

     (c) You must retain, in the Source form of any Derivative Works that You distribute, all copyright, patent, trademark, and attribution notices from the Source form of the Work, excluding those notices that do not pertain to any part of the Derivative Works; and

     (d) If the Work includes a "NOTICE" text file as part of its distribution, then any Derivative Works that You distribute must include a readable copy of the attribution notices contained within such NOTICE file, excluding those notices that do not pertain to any part of the Derivative Works, in at least one of the following places: within a NOTICE text file distributed as part of the Derivative Works; within the Source form or documentation, if provided along with the Derivative Works; or, within a display generated by the Derivative Works, if and wherever such third-party notices normally appear. The contents of the NOTICE file are for informational purposes only and do not modify the License. You may add Your own attribution notices within Derivative Works that You distribute, alongside or as an addendum to the NOTICE text from the Work, provided that such additional attribution notices cannot be construed as modifying the License.

     You may add Your own copyright statement to Your modifications and may provide additional or different license terms and conditions for use, reproduction, or distribution of Your modifications, or for any such Derivative Works as a whole, provided Your use, reproduction, and distribution of the Work otherwise complies with the conditions stated in this License.

5. Submission of Contributions. Unless You explicitly state otherwise, any Contribution intentionally submitted for inclusion in the Work by You to the Licensor shall be under the terms and conditions of this License, without any additional terms or conditions. Notwithstanding the above, nothing herein shall supersede or modify the terms of any separate license agreement you may have executed with Licensor regarding such Contributions.

6. Trademarks. This License does not grant permission to use the trade names, trademarks, service marks, or product names of the Licensor, except as required for reasonable and customary use in describing the origin of the Work and reproducing the content of the NOTICE file.

7. Disclaimer of Warranty. Unless required by applicable law or agreed to in writing, Licensor provides the Work (and each Contributor provides its Contributions) on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied, including, without limitation, any warranties or conditions of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A PARTICULAR PURPOSE. You are solely responsible for determining the appropriateness of using or redistributing the Work and assume any risks associated with Your exercise of permissions under this License.

8. Limitation of Liability. In no event and under no legal theory, whether in tort (including negligence), contract, or otherwise, unless required by applicable law (such as deliberate and grossly negligent acts) or agreed to in writing, shall any Contributor be liable to You for damages, including any direct, indirect, special, incidental, or consequential damages of any character arising as a result of this License or out of the use or inability to use the Work (including but not limited to damages for loss of goodwill, work stoppage, computer failure or malfunction, or any and all other commercial damages or losses), even if such Contributor has been advised of the possibility of such damages.

9. Accepting Warranty or Additional Liability. While redistributing the Work or Derivative Works thereof, You may choose to offer, and charge a fee for, acceptance of support, warranty, indemnity, or other liability obligations and/or rights consistent with this License. However, in accepting such obligations, You may act only on Your own behalf and on Your sole responsibility, not on behalf of any other Contributor, and only if You agree to indemnify, defend, and hold each Contributor harmless for any liability incurred by, or claims asserted against, such Contributor by reason of your accepting any such warranty or additional liability.

END OF TERMS AND CONDITIONS

APPENDIX: How to apply the Apache License to your work.

To apply the Apache License to your work, attach the following boilerplate notice, with the fields enclosed by brackets "[]" replaced with your own identifying information. (Don't include the brackets!)  The text should be enclosed in the appropriate comment syntax for the file format. We also recommend that a file or class name and description of purpose be included on the same "printed page" as the copyright notice for easier identification within third-party archives.

Copyright [yyyy] [name of copyright owner]

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```

</details>
