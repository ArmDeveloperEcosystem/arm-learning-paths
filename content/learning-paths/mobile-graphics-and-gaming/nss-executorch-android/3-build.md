---
title: "Build and inspect the Android application"
weight: 4
layout: learningpathall
---

## Fetch the image codec headers

The image codec uses two headers from [stb](https://github.com/nothings/stb). Use the version recorded in the provenance file below. This command verifies each header and its license before saving them.

```bash
python3.12 - <<'PY'
from pathlib import Path
import hashlib
import json
import urllib.request

folder = Path("native/third_party/stb")
manifest = json.loads((folder / "provenance.json").read_text())
for name in ("stb_image.h", "stb_image_write.h", "LICENSE"):
    item = manifest["files"][name]
    with urllib.request.urlopen(item["url"], timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != item["sha256"]:
        raise SystemExit(f"Checksum mismatch for {name}")
    (folder / name).write_bytes(data)
    print(name, "OK")
PY
```

Check for three `OK` lines before building.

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

## Inspect the Android build files

The CMake project builds the native runner. The frame pipeline and Vulkan resource helpers are in the fifth lesson. The packaging script checks the shared libraries and generates the device manifest.

<details>
<summary><code>artifacts/nss-main-20261216/vgf.sh</code></summary>

```bash
set -eu
NSS_ROOT="$PWD"
NSS_NDK="$HOME/Library/Android/sdk/ndk/30.0.15729638"
NSS_VGF_BUILD="$PWD/.cache/nss-dec/vgf"
NSS_ART="$PWD/.cache/nss-dec"
cmake -S "$NSS_ROOT/.cache/src/vgf-lib-0.11.0" -B "$NSS_VGF_BUILD" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$NSS_NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 -DANDROID_STL=c++_shared \
  -DCMAKE_BUILD_TYPE=Release \
  -DFLATBUFFERS_PATH="$NSS_ROOT/.cache/src/vgf-flatbuffers" \
  -DML_SDK_VGF_LIB_BUILD_TESTS=OFF -DML_SDK_VGF_LIB_BUILD_TOOLS=OFF \
  -DML_SDK_VGF_LIB_BUILD_SHARED=OFF \
  -DCMAKE_INSTALL_PREFIX="$NSS_ART/vgf-install" \
  -DCMAKE_INSTALL_INCLUDEDIR=include -DCMAKE_INSTALL_LIBDIR=lib
cmake --build "$NSS_VGF_BUILD" --parallel 8
cmake --install "$NSS_VGF_BUILD"
```

</details>

<details>
<summary><code>experiments/nss-async/CMakeLists.txt</code></summary>

```cmake
cmake_minimum_required(VERSION 3.24)
project(nss_async_foundation LANGUAGES C CXX)

if(NOT NSS_ET_SOURCE)
  message(FATAL_ERROR "Set NSS_ET_SOURCE to the main-based ExecuTorch worktree")
endif()
option(NSS_ASYNC_HOST_TESTS "Build mocked submission lifecycle tests" ON)
option(NSS_ASYNC_SANITIZE "Use address/undefined behavior sanitizers" OFF)

if(NSS_ASYNC_HOST_TESTS)
  set(EXECUTORCH_BUILD_XNNPACK OFF CACHE BOOL "" FORCE)
  set(EXECUTORCH_BUILD_CPUINFO OFF CACHE BOOL "" FORCE)
  set(EXECUTORCH_BUILD_PTHREADPOOL OFF CACHE BOOL "" FORCE)
  set(EXECUTORCH_BUILD_VULKAN OFF CACHE BOOL "" FORCE)
  set(EXECUTORCH_BUILD_VGF OFF CACHE BOOL "" FORCE)
  set(EXECUTORCH_BUILD_EXECUTOR_RUNNER OFF CACHE BOOL "" FORCE)
  set(EXECUTORCH_BUILD_PORTABLE_OPS OFF CACHE BOOL "" FORCE)
  set(EXECUTORCH_BUILD_EXTENSION_DATA_LOADER ON CACHE BOOL "" FORCE)
  set(Python3_EXECUTABLE "${CMAKE_CURRENT_SOURCE_DIR}/../../.cache/nss-dec/venv/bin/python" CACHE FILEPATH "")
  add_subdirectory("${NSS_ET_SOURCE}" executorch)
  enable_testing()
  set(INSTALL_GTEST OFF CACHE BOOL "" FORCE)
  add_subdirectory("${NSS_ET_SOURCE}/third-party/googletest" googletest)
  add_executable(vgf_submission_test
    "${NSS_ET_SOURCE}/backends/arm/test/vgf_submission_test.cpp")
  target_compile_features(vgf_submission_test PRIVATE cxx_std_17)
  target_compile_options(vgf_submission_test PRIVATE -Wall -Wextra -Werror)
  target_include_directories(vgf_submission_test PRIVATE
    "${NSS_ET_SOURCE}/.."
    "${NSS_ET_SOURCE}/backends/vulkan/third-party/Vulkan-Headers/include")
  target_link_libraries(vgf_submission_test PRIVATE GTest::gtest_main)
  if(NSS_ASYNC_SANITIZE)
    target_compile_options(vgf_submission_test PRIVATE
      -fsanitize=address,undefined -fno-omit-frame-pointer)
    target_link_options(vgf_submission_test PRIVATE -fsanitize=address,undefined)
  endif()
  add_executable(vgf_prepared_execution_test
    "${NSS_ET_SOURCE}/backends/arm/test/vgf_prepared_execution_test.cpp"
    "${NSS_ET_SOURCE}/backends/arm/runtime/VGFPreparedExecution.cpp"
    "${NSS_ET_SOURCE}/backends/arm/runtime/VGFExternalIO.cpp")
  target_compile_features(vgf_prepared_execution_test PRIVATE cxx_std_17)
  target_compile_options(vgf_prepared_execution_test PRIVATE -Wall -Wextra -Werror)
  target_include_directories(vgf_prepared_execution_test PRIVATE
    "${NSS_ET_SOURCE}/.." "${NSS_ET_SOURCE}/runtime/core/portable_type/c10"
    "${CMAKE_BINARY_DIR}/schema/include" "${NSS_ET_SOURCE}/third-party/flatbuffers/include"
    "${NSS_ET_SOURCE}/backends/vulkan/third-party/Vulkan-Headers/include")
  target_link_libraries(vgf_prepared_execution_test PRIVATE GTest::gtest_main executorch_core)
  if(NSS_ASYNC_SANITIZE)
    target_compile_options(vgf_prepared_execution_test PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
    target_link_options(vgf_prepared_execution_test PRIVATE -fsanitize=address,undefined)
  endif()
  include(GoogleTest)
  gtest_discover_tests(vgf_prepared_execution_test)
  gtest_discover_tests(vgf_submission_test)
else()
  add_subdirectory("${NSS_ET_SOURCE}" executorch)
endif()

set(VGF_ASYNC_INSPECT_ONLY ${NSS_ASYNC_HOST_TESTS} CACHE BOOL "" FORCE)
add_subdirectory("${NSS_ET_SOURCE}/examples/arm/vgf_async" vgf_async)
set_target_properties(vgf_async_smoke PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}")

if(NOT NSS_ASYNC_HOST_TESTS)
  add_executable(nss_async_frame_benchmark frame_benchmark.cpp frame_pipeline.cpp ../../native/runtime/image_codec.cpp)
  target_compile_features(nss_async_frame_benchmark PRIVATE cxx_std_17)
  target_compile_options(nss_async_frame_benchmark PRIVATE -fexceptions)
  target_compile_definitions(nss_async_frame_benchmark PRIVATE NX_NSS_CONTEXT_SHARING=1 NX_NSS_BOUNDARY_SHARING=1 NX_NSS_COMMAND_STREAM=1)
  target_include_directories(nss_async_frame_benchmark PRIVATE "${NSS_ET_SOURCE}/.."
    "${NSS_ET_SOURCE}/third-party/json/single_include"
    "${NSS_ET_SOURCE}/backends/vulkan/third-party/Vulkan-Headers/include"
    ../../native/runtime/nss ../../native/third_party/stb)
  target_link_libraries(nss_async_frame_benchmark PRIVATE executorch extension_data_loader extension_tensor vgf_backend vulkan_compute_api dl)
endif()

if(TARGET vgf_async_qualification)
  set_target_properties(vgf_async_qualification PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}")
endif()
```

</details>

<details>
<summary><code>experiments/nss-async/build.py</code></summary>

```python
#!/usr/bin/env python3
"""Build the local async foundation; never connects to an Android device."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("host", "android"))
    parser.add_argument("--source", type=Path, default=root / ".cache/nss-dec/src/executorch")
    parser.add_argument("--ndk", type=Path, default=Path.home() / "Library/Android/sdk/ndk/30.0.15729638")
    parser.add_argument("--vgf", type=Path, default=root / ".cache/nss-dec/vgf-install")
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--evidence", type=Path)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    source = args.source.resolve()
    if not (source / "backends/arm/runtime/VGFSubmission.h").is_file():
        parser.error("source must contain the async foundation patch")
    build = root / f".cache/nss-dec/{args.mode}-build"
    evidence = args.evidence.resolve() if args.evidence else root / "artifacts/nss-main-20261216"
    evidence.mkdir(parents=True, exist_ok=True)
    configure = ["cmake", "-S", str(Path(__file__).parent), "-B", str(build), "-G", "Ninja",
                 f"-DNSS_ET_SOURCE={source}", "-DCMAKE_POLICY_VERSION_MINIMUM=3.5",
                 f"-DPython3_EXECUTABLE={root / '.cache/nss-dec/venv/bin/python'}"]
    if args.mode == "host":
        configure += ["-DNSS_ASYNC_HOST_TESTS=ON", "-DNSS_ASYNC_SANITIZE=ON", "-DCMAKE_BUILD_TYPE=Debug"]
        target = "vgf_submission_test vgf_prepared_execution_test vgf_async_smoke"
    else:
        toolchain = args.ndk.resolve() / "build/cmake/android.toolchain.cmake"
        if not toolchain.is_file() or not (args.vgf / "lib/libvgf.a").is_file():
            parser.error("Android NDK toolchain and Android VGF static library are required")
        configure += ["-DNSS_ASYNC_HOST_TESTS=OFF", f"-DCMAKE_TOOLCHAIN_FILE={toolchain}",
                      "-DANDROID_ABI=arm64-v8a", "-DANDROID_PLATFORM=android-28",
                      "-DANDROID_STL=c++_shared", "-DCMAKE_BUILD_TYPE=Release",
                      "-DEXECUTORCH_BUILD_VGF=ON", f"-DEXECUTORCH_VGF_ROOT={args.vgf.resolve()}",
                      "-DEXECUTORCH_BUILD_VULKAN=ON", "-DEXECUTORCH_BUILD_XNNPACK=OFF",
                      "-DEXECUTORCH_BUILD_EXECUTOR_RUNNER=OFF", "-DEXECUTORCH_BUILD_PORTABLE_OPS=OFF",
                      "-DEXECUTORCH_BUILD_EXTENSION_EVALUE_UTIL=ON",
                      "-DEXECUTORCH_BUILD_EXTENSION_RUNNER_UTIL=ON",
                      "-DEXECUTORCH_BUILD_EXTENSION_DATA_LOADER=ON",
                      "-DEXECUTORCH_BUILD_EXTENSION_TENSOR=ON",
                      "-DEXECUTORCH_ENABLE_EVENT_TRACER=OFF", "-DEXECUTORCH_BUILD_DEVTOOLS=OFF",
                      "-DEXECUTORCH_VGF_ZERO_COPY_IO=ON", "-DEXECUTORCH_VGF_IO_STATS=OFF",
                      "-DEXECUTORCH_ENABLE_LOGGING=ON", "-DEXECUTORCH_LOG_LEVEL=Info",
                      "-DFLATCC_ALLOW_WERROR=OFF"]
        target = "vgf_backend vgf_async_smoke nss_async_frame_benchmark vgf_async_qualification"
    commands = [configure, ["cmake", "--build", str(build), "--target", *target.split(), "--parallel", str(args.jobs)]]
    if args.mode == "host":
        commands.append(["ctest", "--test-dir", str(build), "--output-on-failure",
                         "--output-junit", str(evidence / "host-tests.xml")])
    records = []
    for stage, command in zip(("configure", "build", "test"), commands):
        log = evidence / f"{args.mode}-{stage}.log"
        with log.open("w") as stream:
            result = subprocess.run(command, cwd=root, stdout=stream, stderr=subprocess.STDOUT)
        records.append({"stage": stage, "command": command, "returncode": result.returncode, "log": str(log.relative_to(root))})
        (evidence / f"{args.mode}-commands.json").write_text(json.dumps(records, indent=2) + "\n")
        print(f"{stage}: {'PASS' if result.returncode == 0 else 'FAIL'} — {log.relative_to(root)}", flush=True)
        if result.returncode:
            print("\n".join(log.read_text().splitlines()[-35:]))
            return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

</details>

<details>
<summary><code>experiments/nss-async/frame_benchmark.cpp</code></summary>

```cpp
// SPDX-License-Identifier: Apache-2.0
#include "gpu_boundary.h"
#include "pipeline.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <executorch/backends/arm/runtime/VGFSharedDevice.h>
#include <executorch/backends/vulkan_shared/runtime/SharedVulkanDeviceRegistry.h>
#include <executorch/backends/arm/runtime/VGFPreparedExecution.h>
#include <executorch/examples/arm/vgf_async/application_allocations.h>
#include <executorch/extension/data_loader/file_data_loader.h>
#include <executorch/extension/tensor/tensor_ptr.h>
#include <executorch/runtime/executor/program.h>
#include <executorch/runtime/platform/runtime.h>
#include <memory>
#include <stdexcept>
using namespace executorch::runtime;
namespace shared_vk = executorch::backends::vulkan_shared;
struct SharedRegistration {
  shared_vk::SharedVulkanDevicePtr device;
  ~SharedRegistration() {
    auto& registry = shared_vk::SharedVulkanDeviceRegistry::Get();
    const shared_vk::SharedVulkanDeviceKey key{"nss-main", 0};
    if (registry.lookup(key) == device) {
      (void)registry.unregister_device(key);
    }
  }
};
namespace ext = executorch::extension;
namespace vgf = executorch::backends::vgf;
namespace nx_nss {
static size_t calls = 0;
void benchmark_logging(bool) {}
size_t delegate_calls() { return calls; }
void record_delegate_call() { ++calls; }
} // namespace nx_nss
static void require(bool ok, const char *msg) {
  if (!ok)
    throw std::runtime_error(msg);
}
struct Storage {
  // Destruction order: manager/allocators/storage -> Program -> loader.
  std::unique_ptr<ext::FileDataLoader> loader;
  std::unique_ptr<Program> program;
  ext::TensorPtr input_tensor;
  std::vector<uint8_t> arena;
  std::unique_ptr<MemoryAllocator> allocator;
  std::vector<std::vector<uint8_t>> planned_storage;
  std::vector<Span<uint8_t>> spans;
  std::unique_ptr<HierarchicalAllocator> planned;
  std::unique_ptr<MemoryManager> manager;
};

int main(int argc, char **argv) {
  try {
    require(argc == 7 || argc == 8,
            "Usage: runner MODEL SEQUENCE SHADERS "
            "separate|combined|deferred OUTPUT resident|streamed "
            "[owned|external|registered]");
    const std::string mode = argv[4];
    require(mode == "separate" || mode == "combined" || mode == "deferred",
            "Invalid mode");
    const std::string residency = argv[6];
    require(residency == "resident" || residency == "streamed",
            "Invalid residency");
    setenv("ET_VGF_PREPARED_GRAPHICS", "1", 1);
    setenv("EXECUTORCH_VGF_FUSED_REQUIRE_GRAPHICS_QUEUE", "1", 1);
    setenv("ET_VGF_ZERO_COPY", "1", 1);
    setenv("NX_NSS_RESIDENT_INPUTS", residency == "resident" ? "1" : "0", 1);
    setenv("NX_NSS_DEFER_REPORT", "1", 1);
    setenv("NX_NSS_DEFER_COMPLETION", mode == "deferred" ? "1" : "0", 1);
    setenv("NX_VGF_COMMAND_STREAM", mode == "separate" ? "0" : "1", 1);
    setenv("NX_VGF_SHARE_CONTEXT", "1", 1);
    setenv("NX_NSS_TEMPORAL_ALIAS", "0", 1);
    using StartupClock = std::chrono::steady_clock;
    const auto startup_begin = StartupClock::now();
    runtime_init();
    shared_vk::SharedVulkanRuntimeConfig config;
    config.device_name = "nss-main";
    config.device_mode = shared_vk::SharedDeviceMode::kCreateOnly;
    auto device = vgf::resolve_vgf_shared_device(config);
    require(device.ok(), "Shared VGF device creation failed");
    SharedRegistration registration{device.get()};
    const std::string allocation_mode = argc == 8 ? argv[7] : "owned";
    require(allocation_mode == "owned" || allocation_mode == "external" ||
                allocation_mode == "registered",
            "Invalid allocation mode");
    auto registered = std::make_shared<vgf_example::RegisteredAllocations>();
    vgf_example::RegistrationGuard guard{"nss-frame"};
    BackendOptions<3> options;
    require(options.set_option("vulkan_shared_device_name", "nss-main") == Error::Ok &&
            options.set_option("vulkan_shared_device_mode", "lookup_only") == Error::Ok,
            "Shared device options failed");
    LoadBackendOptionsMap backend_options;
    if (allocation_mode == "registered") {
      require(vgf::register_external_io(
                  guard.name, vgf_example::nss_registration(registered)) ==
                  Error::Ok,
              "Registration failed");
      require(options.set_option(vgf::kExternalIOOption, guard.name) == Error::Ok, "External IO option failed");
    }
    require(backend_options.set_options("VgfBackend", options.view()) == Error::Ok, "VGF options failed");
    auto storage = std::make_shared<Storage>();
    auto loader = ext::FileDataLoader::from(argv[1]);
    require(loader.ok(), "Cannot open PTE");
    storage->loader =
        std::make_unique<ext::FileDataLoader>(std::move(loader.get()));
    auto program = Program::load(storage->loader.get());
    require(program.ok(), "Cannot load PTE");
    storage->program = std::make_unique<Program>(std::move(program.get()));
    auto meta = storage->program->method_meta("forward");
    require(meta.ok(), "No forward method");
    require(meta->is_direct_static_delegate("VgfBackend") &&
                meta->num_inputs() == 1 && meta->num_outputs() == 2,
            "Expected direct NSS graph");
    storage->arena.resize(16 * 1024 * 1024);
    storage->allocator = std::make_unique<MemoryAllocator>(
        storage->arena.size(), storage->arena.data());
    storage->planned_storage.reserve(meta->num_memory_planned_buffers());
    for (size_t i = 0; i < meta->num_memory_planned_buffers(); ++i) {
      auto bytes = meta->memory_planned_buffer_size(i);
      require(bytes.ok(), "Cannot inspect planned buffers");
      storage->planned_storage.emplace_back(bytes.get());
      auto &buffer = storage->planned_storage.back();
      storage->spans.emplace_back(buffer.data(), buffer.size());
    }
    storage->planned = std::make_unique<HierarchicalAllocator>(
        Span<Span<uint8_t>>(storage->spans.data(), storage->spans.size()));
    storage->manager = std::make_unique<MemoryManager>(storage->allocator.get(),
                                                       storage->planned.get());
    const auto method_begin = StartupClock::now();
    auto loaded = storage->program->load_method(
        "forward", storage->manager.get(), nullptr, nullptr,
        &backend_options);
    require(loaded.ok(), "Method load failed");
    auto method = std::make_unique<Method>(std::move(loaded.get()));

    const auto method_loaded = StartupClock::now();
    vgf::VgfPreparedMethodResources resources;
    resources.backing_owner = storage;
    resources.method = std::move(method);
    auto result = vgf::prepare_vgf_method(std::move(resources));
    require(result.ok(), "Cannot prepare NSS Method");
    auto prepared = std::move(result.get());
    require(prepared.context().device == registration.device->device(),
            "VGF did not reuse the registered Vulkan device");
    const auto method_prepared = StartupClock::now();
    if (allocation_mode == "external") {
      auto application = vgf_example::allocate_io(prepared, 1, 2);
      require(prepared.bind_external_io(application) == Error::Ok,
              "Application allocation binding failed");
    }

    const auto external_bound = StartupClock::now();
    vgf::NssBoundaryLease boundary;
    boundary.execution = &prepared;
    boundary.device = prepared.context().device;
    const std::array<std::vector<int64_t>, 3> shapes{
        {{1, 544, 960, 12}, {1, 136, 240, 36}, {1, 544, 960, 4}}};
    vgf::VgfIOBindingSetRequest binding_request;
    binding_request.expected_device = boundary.device;
    binding_request.expected_queue_family_index =
        prepared.context().queue_family_index;
    for (size_t i = 0; i < shapes.size(); ++i) {
      size_t bytes = 1;
      for (auto dim : shapes[i])
        bytes *= static_cast<size_t>(dim);
      binding_request.bindings.push_back(
          {i == 0 ? vgf::SlotType::Input : vgf::SlotType::Output,
           i == 0 ? 0 : i - 1,
           vgf::ExternalIOTarget::Tensor,
           {shapes[i], VK_FORMAT_R8_SINT, bytes,
            VK_BUFFER_USAGE_STORAGE_BUFFER_BIT |
                VK_BUFFER_USAGE_TRANSFER_SRC_BIT |
                VK_BUFFER_USAGE_TRANSFER_DST_BIT}});
    }
    auto bindings = prepared.acquire_io_bindings(binding_request);
    require(bindings.ok(), "NSS tensor bindings rejected: "
                           "context/layout/format/usage/allocation mismatch");
    for (size_t i = 0; i < boundary.buffers.size(); ++i)
      boundary.buffers[i] = std::move(bindings->bindings[i].resource);
    const auto bindings_ready = StartupClock::now();
    const auto elapsed_ms = [](auto begin, auto end) {
      return std::chrono::duration<double, std::milli>(end - begin).count();
    };
    auto report = nx_nss::run_pipeline(
        argv[2], argv[3], argv[5], true, "VgfBackend", true,
        std::getenv("NX_SUSTAIN_GPU_QUERIES") != nullptr, &boundary);
    report["startup"] = {
        {"scope", "Runtime initialization through prepared Method and acquired "
                  "IO bindings; excludes shader/pipeline construction, capture "
                  "uploads, first inference and process launch"},
        {"before_method_ms", elapsed_ms(startup_begin, method_begin)},
        {"method_load_ms", elapsed_ms(method_begin, method_loaded)},
        {"prepare_ms", elapsed_ms(method_loaded, method_prepared)},
        {"post_load_binding_ms", elapsed_ms(method_prepared, external_bound)},
        {"acquire_bindings_ms", elapsed_ms(external_bound, bindings_ready)},
        {"model_and_boundary_ready_ms",
         elapsed_ms(startup_begin, bindings_ready)}};
    report["runtime_program"] =
        "ExecuTorch main prepared VGF with direct GPU boundary sharing";
    report["shared_device_verified"] = true;
    report["execution_mode"] = mode;
    report["allocation_mode"] = allocation_mode;
    if (allocation_mode != "owned") {
      report["io_mode"] = "application_owned_shared_boundary";
      report["buffer_interop"] =
          "Application-owned buffers and same-device memory shared with VGF "
          "tensor views; nonzero allocation offsets. Temporal GPU copy "
          "retained.";
    }
    report["resource_binding_api"] =
        allocation_mode != "owned"
            ? "typed application-owned same-device Tensor binding set"
            : "typed VGF-owned Tensor binding set; no application resource "
              "import";
    const auto stats = prepared.allocation_stats();
    report["allocation_stats"] = {
        {"owned_boundary_allocations", stats.owned_boundary_allocations},
        {"owned_boundary_bytes", stats.owned_boundary_bytes},
        {"application_boundary_bindings", stats.application_boundary_bindings}};
    if (allocation_mode == "registered")
      require(stats.owned_boundary_allocations == 0 &&
                  stats.application_boundary_bindings == 3,
              "Redundant boundary allocation detected");
    report["game_engine_integration"] = false;
    report["overlap_experiment"] = false;
    const auto serialized = report.dump(2) + "\n";
    nx_nss::write(std::filesystem::path(argv[5]) / "pipeline.json",
                  serialized.data(), serialized.size());
    std::printf("PASS %s frames=%zu\n", mode.c_str(), report["frames"].size());
    return 0;
  } catch (const std::exception &e) {
    std::fprintf(stderr, "FAIL: %s\n", e.what());
    return 1;
  }
}
```

</details>

<details>
<summary><code>experiments/nss-async/package_main.py</code></summary>

```python
"""Assemble and check the local Android NSS three-frame replay without ADB."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import tarfile

root = Path(__file__).resolve().parents[2]
art = root / "artifacts"
out = art / "nss-main-20261216"
build = root / ".cache/nss-dec"
android = build / "android-build"
llvm = Path.home() / "Library/Android/sdk/ndk/30.0.15729638/toolchains/llvm/prebuilt/darwin-x86_64"
runtime = out / "runtime"
runtime.mkdir(exist_ok=True)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

for name in ("nss_async_frame_benchmark", "vgf_async_qualification", "vgf_async_smoke"):
    shutil.copy2(android / name, runtime / name)
shutil.copy2(android / "executorch/backends/vulkan_shared/libexecutorch_vulkan_shared_runtime.so", runtime)
shutil.copy2(llvm / "sysroot/usr/lib/aarch64-linux-android/libc++_shared.so", runtime)
for binary in runtime.iterdir():
    elf = subprocess.check_output([llvm / "bin/llvm-readelf", "-h", "-d", binary], text=True)
    assert "AArch64" in elf
    for line in elf.splitlines():
        if "(NEEDED)" in line:
            dep = line.split("[")[1].split("]")[0]
            assert (runtime / dep).exists() or dep in {"libc.so","libm.so","libdl.so","liblog.so","libandroid.so","libvulkan.so"}, dep
    if binary.name != "libc++_shared.so":
        subprocess.run([llvm / "bin/llvm-strip", "--strip-debug", binary], check=True)
assets = out / "assets"
assets.mkdir(exist_ok=True)
shutil.copy2(art / "export/model.pte", assets)
shutil.copy2(art / "nss-sequence-accuracy/capture.bin", assets)
shutil.copy2(art / "nss-sequence-accuracy/sequence.json", assets / "smoke-sequence.json")
shutil.copytree(art / "shaders", assets / "shaders", dirs_exist_ok=True)
shutil.copy2(root / "expected.sha256", assets)
inspection = subprocess.check_output([build / "host-build/vgf_async_smoke","inspect", assets / "model.pte"],text=True)
assert "direct_static_vgf=true" in inspection
(out / "inspection.txt").write_text(inspection)
files = [p for folder in (runtime,assets) for p in sorted(folder.rglob("*")) if p.is_file()]
(out / "SHA256SUMS").write_text("".join(digest(p)+"  "+str(p.relative_to(out))+"\n" for p in files))
archive = out / "nss-android-arm64.tar.gz"
with tarfile.open(archive, "w:gz") as tar:
    for p in files + [out / "SHA256SUMS"]:
        tar.add(p, arcname=p.relative_to(out))
with tarfile.open(archive) as tar:
    for p in files:
        assert tar.extractfile(str(p.relative_to(out))).read() == p.read_bytes()
print(inspection, archive, archive.stat().st_size)
```

</details>

<details>
<summary><code>native/runtime/image_codec.cpp</code></summary>

```cpp
#define STBI_ONLY_PNG
#define STBI_ONLY_JPEG
#define STBI_MAX_DIMENSIONS 16384
#define STB_IMAGE_IMPLEMENTATION
#include "../third_party/stb/stb_image.h"
#define STB_IMAGE_WRITE_IMPLEMENTATION
#include "../third_party/stb/stb_image_write.h"
```

</details>

<details>
<summary><code>native/runtime/nss/contracts.h</code></summary>

```cpp
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>
#include <nlohmann/json.hpp>

namespace nx_nss {
using Json = nlohmann::json;
using Bytes = std::vector<uint8_t>;
constexpr int W = 960, H = 540, P = 544, OW = 1920, OH = 1080;
constexpr size_t INPUT_BYTES = size_t(W) * P * 12;
constexpr size_t KPN_BYTES = size_t(W / 4) * (P / 4) * 36;
constexpr size_t TEMPORAL_BYTES = size_t(W) * P * 4;
// Literal error messages need no allocation on the successful per-element path.
inline void require(bool ok, const char* message) {
  if (!ok) throw std::runtime_error(message);
}
inline void require(bool ok, const std::string& message) {
  if (!ok) throw std::runtime_error(message);
}
inline Bytes read(const std::filesystem::path& path) {
  std::ifstream f(path, std::ios::binary | std::ios::ate);
  require(bool(f), "Cannot read " + path.string());
  auto n = f.tellg();
  require(n >= 0 && n <= 128 * 1024 * 1024, "Input exceeds 128 MiB limit");
  Bytes bytes(static_cast<size_t>(n));
  f.seekg(0);
  f.read(reinterpret_cast<char*>(bytes.data()), bytes.size());
  require(bool(f), "Incomplete read: " + path.string());
  return bytes;
}
inline void write(const std::filesystem::path& path, const void* p, size_t n) {
  std::ofstream f(path, std::ios::binary);
  f.write(static_cast<const char*>(p), n);
  require(bool(f), "Cannot write " + path.string());
}
inline std::filesystem::path asset(const std::filesystem::path& root, const std::string& name) {
  const std::filesystem::path relative(name);
  require(!relative.empty() && !relative.is_absolute(), "Asset path must be relative");
  for (const auto& part : relative) require(part != "..", "Asset path escapes bundle");
  const auto base = std::filesystem::canonical(root);
  const auto result = std::filesystem::canonical(base / relative);
  const auto inside = result.lexically_relative(base);
  require(!inside.empty() && *inside.begin() != "..", "Asset symlink escapes bundle");
  return result;
}
template<class T> inline T load(const Bytes& b, size_t offset) {
  require(offset + sizeof(T) <= b.size(), "Truncated binary metadata");
  T value; std::memcpy(&value, b.data() + offset, sizeof(T)); return value;
}
template<class T> inline void store(Bytes& b, size_t offset, T value) {
  require(offset + sizeof(T) <= b.size(), "Invalid metadata offset");
  std::memcpy(b.data() + offset, &value, sizeof(T));
}
// Public assets use uncompressed, single-mip DX10 DDS. Preserve their texel
// bytes; Vulkan performs the packed-float/SNORM sampling on the device.
inline Bytes dds(const std::filesystem::path& path, uint32_t w, uint32_t h,
                 uint32_t dxgi, size_t bytes_per_pixel) {
  auto b = read(path);
  require(b.size() >= 148 && std::memcmp(b.data(), "DDS ", 4) == 0,
          "Expected DX10 DDS: " + path.string());
  require(load<uint32_t>(b, 4) == 124 && load<uint32_t>(b, 76) == 32 &&
          load<uint32_t>(b, 12) == h && load<uint32_t>(b, 16) == w &&
          load<uint32_t>(b, 28) <= 1 && load<uint32_t>(b, 84) == 0x30315844 &&
          load<uint32_t>(b, 128) == dxgi && load<uint32_t>(b, 132) == 3 &&
          load<uint32_t>(b, 136) == 0 && load<uint32_t>(b, 140) == 1 &&
          b.size() == 148 + size_t(w) * h * bytes_per_pixel,
          "DDS format/extent/mip/array mismatch: " + path.string());
  return Bytes(b.begin() + 148, b.end());
}
inline Bytes push_npy(const std::filesystem::path& path, size_t expected) {
  auto b = read(path);
  require(b.size() >= 10 && std::memcmp(b.data(), "\x93NUMPY", 6) == 0 && b[7] == 0,
          "Invalid push-constant NPY");
  require(b[6] == 1 || b[6] == 2, "Unsupported NPY version");
  size_t start = b[6] == 1 ? 10 : 12;
  size_t count = b[6] == 1 ? load<uint16_t>(b, 8) : load<uint32_t>(b, 8);
  require(start + count <= b.size(), "Truncated NPY header");
  std::string header(b.begin() + start, b.begin() + start + count);
  require(header.find("'descr': '|i1'") != std::string::npos &&
          header.find("'fortran_order': False") != std::string::npos &&
          header.find("'shape': (" + std::to_string(expected) + ",)") != std::string::npos &&
          b.size() == start + count + expected, "NPY push-constant contract mismatch");
  return Bytes(b.begin() + start + count, b.end());
}
struct Frame {
  Bytes colour, depth, motion, scatter_push, pre_push, post_push;
  Bytes seed_colour, seed_temporal, seed_derivative;
  bool reset = false, seed = false, save = true, save_linear = false;
};
inline Bytes read_slice(const std::filesystem::path& path, uint64_t offset, size_t bytes) {
  std::ifstream f(path,std::ios::binary|std::ios::ate);
  require(bool(f),"Cannot open raw capture");
  const auto length=f.tellg();
  require(length>=0 && offset<=uint64_t(length) && bytes<=uint64_t(length)-offset,
          "Raw capture slice outside file");
  Bytes b(bytes);f.seekg(offset);f.read(reinterpret_cast<char*>(b.data()),bytes);
  require(bool(f),"Truncated raw capture slice");return b;
}
inline uint32_t half_to_ufloat(uint16_t bits,unsigned mantissa) {
  require((bits&0x7c00)!=0x7c00 && (!(bits&0x8000) || (bits&0x7fff)==0),"Invalid captured HDR colour");
  bits &= 0x7fff;
  const unsigned shift=10-mantissa;
  // Shared exponent bias: reduce FP16 mantissa with round-to-nearest-even.
  const uint32_t rounded=(uint32_t(bits)+((1u<<(shift-1))-1)+((bits>>shift)&1))>>shift;
  return std::min(rounded,(31u<<mantissa)-1);
}
inline Frame load_raw_frame(const std::filesystem::path& root,const Json& frame) {
  constexpr size_t pixels=size_t(W)*H, colour_bytes=pixels*3*2, depth_bytes=pixels*4, motion_bytes=pixels*2*2;
  auto raw=read_slice(asset(root,frame.at("capture").get<std::string>()),frame.at("offset").get<uint64_t>(),
                      colour_bytes+depth_bytes+motion_bytes);
  Frame f;f.colour.resize(pixels*4);f.motion.resize(motion_bytes);
  f.depth=Bytes(raw.begin()+colour_bytes,raw.begin()+colour_bytes+depth_bytes);
  for(size_t pixel=0;pixel<pixels;++pixel) {
    uint32_t packed=half_to_ufloat(load<uint16_t>(raw,pixel*2),6) |
      (half_to_ufloat(load<uint16_t>(raw,(pixels+pixel)*2),6)<<11) |
      (half_to_ufloat(load<uint16_t>(raw,(2*pixels+pixel)*2),5)<<22);
    store<uint32_t>(f.colour,pixel*4,packed);
    // Dataset channels are (row,column); Vulkan RG motion is (x,y).
    const size_t base=colour_bytes+depth_bytes;
    store<uint16_t>(f.motion,pixel*4,load<uint16_t>(raw,base+(pixels+pixel)*2));
    store<uint16_t>(f.motion,pixel*4+2,load<uint16_t>(raw,base+pixel*2));
  }
  const auto& metadata=frame.at("metadata");
  require(metadata.at("render_size_yx")==Json::array({H,W}),"Captured render dimensions mismatch");
  const auto depth=metadata.at("depth_params").get<std::array<float,4>>();
  const auto jitter=metadata.at("jitter_yx").get<std::array<float,2>>();
  for(float v:depth) require(std::isfinite(v),"Invalid captured depth parameters");
  const float exposure=std::exp(frame.value("exposure_override_log",metadata.at("exposure_log").get<float>()));
  require(std::isfinite(exposure)&&exposure>0,"Invalid captured exposure");
  f.scatter_push.resize(40);f.pre_push.resize(144);f.post_push.resize(120);
  auto f2=[](Bytes& b,int off,float x,float y){store<float>(b,off,x);store<float>(b,off+4,y);};
  auto i2=[](Bytes& b,int off,int x,int y){store<int>(b,off,x);store<int>(b,off+4,y);};
  f2(f.scatter_push,0,2,2);f2(f.scatter_push,8,.5f,.5f);i2(f.scatter_push,16,W/2,H/2);
  f2(f.scatter_push,24,W,H);f2(f.scatter_push,32,2.f/W,2.f/H);
  for(int i=0;i<4;++i)store<float>(f.pre_push,i*4,depth[i]);
  f2(f.pre_push,16,jitter[1],jitter[0]);f2(f.pre_push,24,jitter[1]/W,jitter[0]/H);
  f2(f.pre_push,48,1,1);f2(f.pre_push,56,1,1);i2(f.pre_push,64,W,H);i2(f.pre_push,72,W,H);i2(f.pre_push,80,W,P);
  f2(f.pre_push,88,1.f/W,1.f/H);f2(f.pre_push,96,1.f/W,1.f/H);f2(f.pre_push,104,1.f/W,1.f/P);
  f2(f.pre_push,112,2.f/W,2.f/H);f2(f.pre_push,120,W,H);f2(f.pre_push,128,exposure,1.f/exposure);
  store<float>(f.pre_push,136,1.37e-5f*std::sqrt(1+depth[2]*depth[2]+depth[3]*depth[3])*std::hypot(float(W),float(H)));
  store<float>(f.pre_push,140,1+2*std::min(1.f,std::hypot(float(W),float(H))/std::hypot(1920.f,1080.f)));
  f2(f.post_push,0,2,2);f2(f.post_push,8,.5f,.5f);i2(f.post_push,16,OW,OH);i2(f.post_push,24,W,H);
  i2(f.post_push,32,W/4,P/4);f2(f.post_push,40,1.f/OW,1.f/OH);f2(f.post_push,48,1.f/W,1.f/H);
  f2(f.post_push,56,4.f/W,4.f/P);f2(f.post_push,64,1.f,float(H)/P);f2(f.post_push,72,.25f,.25f);
  i2(f.post_push,80,2,2);f2(f.post_push,88,exposure,1.f/exposure);
  i2(f.post_push,104,(int(std::floor((jitter[1]+.5f)*2))-1+2)%2,(int(std::floor((jitter[0]+.5f)*2))-1+2)%2);
  i2(f.post_push,112,W,H);return f;
}
inline Frame load_frame(const std::filesystem::path& root, const Json& frame) {
  Frame f;
  const auto format=frame.value("source_format",std::string("dds"));
  require(format=="dds" || format=="safetensors_chw_raw","Unknown captured frame format");
  if(format=="safetensors_chw_raw") f=load_raw_frame(root,frame);
  f.reset = frame.value("reset", false); f.seed = frame.contains("history_seed");
  f.save = frame.value("save", true);
  f.save_linear = frame.value("save_linear",false);
  require(!(f.reset && f.seed), "Choose reset or history seed, not both");
  auto file = [&](const char* key) { return asset(root, frame.at(key).get<std::string>()); };
  if(format=="dds") {
  f.colour = dds(file("colour"), W, H, 26, 4);
  f.depth = dds(file("depth"), W, H, 41, 4);
  f.motion = dds(file("motion"), W, H, 34, 4);
  f.scatter_push = push_npy(file("scatter_push"), 40);
  f.pre_push = push_npy(file("pre_push"), 144);
  f.post_push = push_npy(file("post_push"), 120);
  }
  auto dims = [](const Bytes& b, int offset, int w, int h) {
    require(load<int>(b, offset) == w && load<int>(b, offset + 4) == h,
            "Push constants do not match fixed High 960x540 graph");
  };
  dims(f.scatter_push, 16, W/2, H/2);
  dims(f.pre_push, 64, W, H); dims(f.pre_push, 72, W, H); dims(f.pre_push, 80, W, P);
  dims(f.post_push, 16, OW, OH); dims(f.post_push, 24, W, H);
  dims(f.post_push, 32, W/4, P/4); dims(f.post_push, 80, 2, 2); dims(f.post_push, 112, W, H);
  const float exposure = load<float>(f.pre_push, 128);
  require(std::isfinite(exposure) && exposure > 0 &&
          load<float>(f.post_push, 88) == exposure &&
          std::abs(load<float>(f.pre_push, 132) * exposure - 1) < 1e-5 &&
          load<float>(f.post_push, 92) == load<float>(f.pre_push, 132), "Invalid exposure metadata");
  for (int offset : {16, 20}) {
    float jitter = load<float>(f.pre_push, offset);
    require(std::isfinite(jitter) && jitter >= -.5f && jitter < .5f,
            "Static 2x shader requires jitter in [-0.5, 0.5)");
  }
  if (f.seed) {
    auto source = [&](const char* key) { return asset(root, frame.at("history_seed").at(key).get<std::string>()); };
    f.seed_colour = dds(source("colour"), OW, OH, 26, 4);
    f.seed_temporal = dds(source("temporal"), W, P, 31, 4);
    f.seed_derivative = dds(source("derivative"), W, P, 31, 4);
  }
  return f;
}
struct HistoryState {
  bool valid = false;
  std::array<float,4> jitter{};
  void prepare(Frame& frame) {
    require(valid || frame.seed || frame.reset, "First frame needs history seed or reset");
    require(!(frame.seed && frame.reset), "Conflicting history initialization");
    if(frame.reset) {
      jitter.fill(0); std::fill(frame.motion.begin(),frame.motion.end(),0);
    } else if(frame.seed) {
      for(int d=0;d<4;++d) jitter[d]=load<float>(frame.pre_push,32+d*4);
    }
    for(int d=0;d<4;++d) store<float>(frame.pre_push,32+d*4,jitter[d]);
    store<float>(frame.post_push,96,frame.reset?0.f:1.f);
  }
  // Call only after successful reconstruction; failed inference cannot advance
  // the temporal state to a frame that has not been produced.
  void commit(const Frame& frame) {
    for(int d=0;d<4;++d) jitter[d]=load<float>(frame.pre_push,16+d*4);
    valid=true;
  }
};
// R11G11B10 unsigned-float storage -> scene-linear RGB, followed by exposure,
// Reinhard tone mapping and sRGB encoding for a viewable PNG. History stays
// scene-linear on the GPU; this conversion is outside reconstruction timing.
inline float unpack_ufloat(uint32_t bits, unsigned mantissa) {
  const auto exponent = bits >> mantissa;
  const auto fraction = bits & ((1u << mantissa) - 1);
  require(exponent != 31, "Non-finite reconstructed HDR pixel");
  return exponent ? std::ldexp(1.f + float(fraction) / (1u << mantissa), int(exponent) - 15)
                  : std::ldexp(float(fraction), -14 - int(mantissa));
}
inline std::vector<uint8_t> display_rgb(const Bytes& packed, float exposure) {
  require(packed.size() % 4 == 0 && std::isfinite(exposure) && exposure > 0, "Invalid HDR image");
  std::vector<uint8_t> rgb(packed.size()/4*3);
  for (size_t i = 0; i < packed.size()/4; ++i) {
    uint32_t pixel = load<uint32_t>(packed, i*4);
    float c[3] = {unpack_ufloat(pixel & 2047, 6), unpack_ufloat((pixel >> 11) & 2047, 6),
                  unpack_ufloat(pixel >> 22, 5)};
    for (int k=0; k<3; ++k) {
      double e = double(c[k]) * exposure, mapped = e / (1 + e);
      double srgb = mapped <= .0031308 ? 12.92 * mapped : 1.055 * std::pow(mapped, 1./2.4) - .055;
      rgb[i*3+k] = uint8_t(std::nearbyint(std::clamp(srgb, 0., 1.)*255));
    }
  }
  return rgb;
}
} // namespace nx_nss
```

</details>

<details>
<summary><code>native/runtime/nss/gpu_timing.h</code></summary>

```cpp
#pragma once
#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>

namespace nx_nss {
// A host completion bound shorter than the counter period excludes extra wraps.
inline double timestamp_duration_ms(uint64_t start, uint64_t end,
                                    uint32_t valid_bits, double period_ns,
                                    double completion_bound_ms) {
  if (valid_bits == 0 || valid_bits > 64 || !std::isfinite(period_ns) || period_ns <= 0 ||
      !std::isfinite(completion_bound_ms) || completion_bound_ms <= 0)
    throw std::runtime_error("Invalid Vulkan timestamp calibration/completion bound");
  const long double wrap_ns = std::ldexp(static_cast<long double>(period_ns), valid_bits);
  if (completion_bound_ms * 1e6L >= wrap_ns)
    throw std::runtime_error("Vulkan timestamp interval may span multiple counter wraps");
  const uint64_t mask = valid_bits == 64 ? std::numeric_limits<uint64_t>::max() : (uint64_t{1} << valid_bits) - 1;
  const auto ticks = (end - start) & mask;
  const double duration_ms=static_cast<double>(ticks) * period_ns / 1e6;
  if (!std::isfinite(duration_ms) || duration_ms > completion_bound_ms + 2*period_ns/1e6)
    throw std::runtime_error("GPU timestamp duration exceeds enclosing completion interval");
  return duration_ms;
}
} // namespace nx_nss
```

</details>

<details>
<summary><code>native/runtime/nss/logging.h</code></summary>

```cpp
#pragma once
#include <cstddef>
namespace nx_nss {
void benchmark_logging(bool enabled);
size_t delegate_calls();
}
```

</details>

<details>
<summary><code>native/third_party/stb/provenance.json</code></summary>

```json
{
  "repository": "https://github.com/nothings/stb",
  "commit": "2c980bb59875b0d32144a71867fbdebb2f77cd20",
  "license": "MIT or public domain (dual license)",
  "files": {
    "stb_image.h": {
      "url": "https://raw.githubusercontent.com/nothings/stb/2c980bb59875b0d32144a71867fbdebb2f77cd20/stb_image.h",
      "sha256": "594c2fe35d49488b4382dbfaec8f98366defca819d916ac95becf3e75f4200b3"
    },
    "stb_image_write.h": {
      "url": "https://raw.githubusercontent.com/nothings/stb/2c980bb59875b0d32144a71867fbdebb2f77cd20/stb_image_write.h",
      "sha256": "cbd5f0ad7a9cf4468affb36354a1d2338034f2c12473cf1a8e32053cb6914a05"
    },
    "LICENSE": {
      "url": "https://raw.githubusercontent.com/nothings/stb/2c980bb59875b0d32144a71867fbdebb2f77cd20/LICENSE",
      "sha256": "bebfe904b14301657e4e5d655c811d51fd31b97c455b9cc2d8600d6bac6cff63"
    }
  }
}
```

</details>
