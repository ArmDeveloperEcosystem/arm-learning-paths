---
title: Build and run the Conv2D benchmark
description: Convert the Conv2D graph, build the Android benchmark, validate every output element, and compare effective throughput at two performance settings.
weight: 6
draft: true
layout: learningpathall
---

The goal is to see how quickly your phone's neural accelerators can run the dense INT8 Conv2D that you defined. You'll validate every output element before interpreting the throughput result.

On an NX-capable test phone, the median with the default settings reached **22.11 effective TOPS**. A temporary higher-performance setting increased the median to **33.45 effective TOPS**, a **51.3% increase** for this benchmark.

These results are specific to this graph, device, firmware, and operating conditions. They do not represent end-to-end application performance or a guaranteed device specification.

## Create the project

Continue in the terminal where you set `ANDROID_NDK_HOME` and `serial` in [Set up your developer environment](../4-set-up-developer-environment/).

Create a working directory and install the exact Model Converter and NumPy versions used for validation. Save every file in this chapter in this directory.

```bash
mkdir -p nx-conv2d
cd nx-conv2d
python3.10 -m venv .venv
.venv/bin/python -m pip install 'ai-ml-sdk-model-converter==0.10.0' 'numpy==2.0.2'
```

The final installation line is similar to:

```output
Successfully installed ai-ml-sdk-model-converter-0.10.0 numpy-2.0.2
```

## Create the TOSA graph and convert it to VGF

For the inputs and attributes of `CONV2D`, see section 2.3.3 of the [TOSA 1.0 specification](https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html).

The following block is executable TOSA code written in MLIR textual syntax. Model Converter reads it from `conv2d.mlir`. The graph has one operator. For each of the 256 output channels, `tosa.conv2d` slides a 5×5 filter across the input. It reads signed INT8 input and filter values, accumulates into INT32 and uses zero bias, no padding, unit stride, and unit dilation. The `dense<1>` literal sets every INT8 filter coefficient to one.

```text
module {
  func.func @main(%input: tensor<1x516x20x128xi8>)
      -> tensor<1x512x16x256xi32> {
    %filter = "tosa.const"() {values = dense<1> : tensor<256x5x5x128xi8>}
        : () -> tensor<256x5x5x128xi8>
    %bias = "tosa.const"() {values = dense<0> : tensor<256xi32>} : () -> tensor<256xi32>
    %zp = "tosa.const"() {values = dense<0> : tensor<1xi8>} : () -> tensor<1xi8>
    %output = tosa.conv2d %input, %filter, %bias, %zp, %zp {
      acc_type = i32, pad = array<i64: 0, 0, 0, 0>,
      stride = array<i64: 1, 1>, dilation = array<i64: 1, 1>
    } : (tensor<1x516x20x128xi8>, tensor<256x5x5x128xi8>, tensor<256xi32>,
         tensor<1xi8>, tensor<1xi8>) -> tensor<1x512x16x256xi32>
    return %output : tensor<1x512x16x256xi32>
  }
}
```

Convert the graph to a TOSA FlatBuffer, then package it as a VGF with static tensor shapes.

```bash
.venv/bin/model-converter --tosa-flatbuffer --input conv2d.mlir --output conv2d.tosa
.venv/bin/model-converter --input conv2d.tosa --output conv2d.vgf --require-static-shape
test -s conv2d.tosa -a -s conv2d.vgf && echo "TOSA and VGF files ready"
```

The first conversion is silent on success. The VGF conversion and file check end with output similar to:

```output
Successfully saved vgf output to "conv2d.vgf"
TOSA and VGF files ready
```

## Create the input tensor

The VGF contains one graph segment with two external tensor bindings in descriptor set 0.

| Binding | Tensor | Layout and shape | Element type |
| --- | --- | --- | --- |
| 0 | Input | NHWC `[1, 516, 20, 128]` | INT8 |
| 1 | Output | NHWC `[1, 512, 16, 256]` | INT32 |

Save the following code as `inputs.py` to generate reproducible signed input values. The app allocates the output tensor on the phone.

```python
import numpy as np

rng = np.random.default_rng(1)
x = rng.integers(-8, 8, (1, 516, 20, 128), dtype=np.int8)
np.save("input.npy", x)
```

Create `input.npy` in the project directory.

```bash
.venv/bin/python inputs.py
.venv/bin/python -c 'import numpy as np; x=np.load("input.npy"); print(x.shape, x.dtype, x.min(), x.max())'
```

The expected output is:

```output
(1, 516, 20, 128) int8 -8 7
```

This confirms that the generated tensor has the shape and signed INT8 range expected by the graph.

## Measure a batch of graph dispatches in C++

Save the [full C++ source at the end of this chapter](#full-maincpp) as `main.cpp`. As in the MatMul example, `Context` opens the Vulkan device, `DataManager` holds the tensors and VGF, and `Compute` creates the pipeline. The benchmark creates the pipeline once and registers a batch of 32 Conv2D dispatches. Each dispatch writes the same output tensor, so it enables the resource-reuse barrier.

```cpp
constexpr int dispatches = 32, samples = 31;
graph.setupQueryPool(2 * dispatches);
for (int i = 0; i < dispatches; ++i) {
    graph.registerWriteTimestamp(2 * i, vk::PipelineStageFlagBits2::eAllCommands);
    graph.registerPipelineFenced(data, bindings, nullptr, 0, true);
    graph.registerWriteTimestamp(2 * i + 1, vk::PipelineStageFlagBits2::eAllCommands);
}
```

After a two-second warm-up, the app measures **31 batches of 32 Conv2D dispatches** (992 executions). For each batch, it divides the time between the first and last GPU timestamps by 32. It then takes the median of the 31 per-Conv2D times.

The GPU interval includes the dispatches and their barriers. Pipeline creation, uploads, CPU submission, output readback, and the correctness check happen outside that interval.

## Build and deploy to Android

The `fetch.sh` script uses the same compatible source revisions as the [MatMul build](../../nx-101/5-build-application/). Keep these revisions together. Save the following script next to `main.cpp` as `fetch.sh`:

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

fetch() {
  local name="$1" url="$2" revision="$3" path="third_party/$1"
  if [[ ! -d "$path/.git" ]]; then
    mkdir -p "$path"
    git -C "$path" init -q
    git -C "$path" remote add origin "$url"
  fi
  if [[ "$(git -C "$path" rev-parse HEAD 2>/dev/null || true)" != "$revision" ]]; then
    git -C "$path" fetch -q --depth 1 origin "$revision"
    git -C "$path" checkout -q --detach "$revision"
  fi
  printf '%s %s\n' "$name" "$revision"
}

fetch Vulkan-Headers https://github.com/KhronosGroup/Vulkan-Headers.git 8864cdc896bbc2a9b6eb36b3218fc9ef57908d77
fetch flatbuffers https://github.com/google/flatbuffers.git 1c514626e83c20fffa8557e75641848e1e15cd5e
fetch vgf-lib https://github.com/arm/ai-ml-sdk-vgf-library.git b21091b9d81efeea582ae9e0c21a4684d7aa8954
fetch scenario-runner https://github.com/arm/ai-ml-sdk-scenario-runner.git e7481c62116f8663b8aafc83ee8fdd563e6253cb
fetch argparse https://github.com/p-ranav/argparse.git 3eda91b2e1ce7d569f84ba295507c4cd8fd96910
fetch json https://github.com/nlohmann/json.git 9cca280a4d0ccf0c08f47a99aa71d1b0e52f8d03
fetch SPIRV-Headers https://github.com/KhronosGroup/SPIRV-Headers.git 8c5559c134abcf432ec59db842404087b9906c1a
fetch SPIRV-Tools https://github.com/KhronosGroup/SPIRV-Tools.git 605a0154c7743ed4239c0eb7f3c61f17ffde4fd0
fetch glslang https://github.com/KhronosGroup/glslang.git 275822a6261ee689aadb1da5f09a0ec2f058685c
```

Run the script:

```bash
bash fetch.sh
```

The output lists the revision selected for each dependency. It is similar to:

```output
Vulkan-Headers 8864cdc896bbc2a9b6eb36b3218fc9ef57908d77
flatbuffers 1c514626e83c20fffa8557e75641848e1e15cd5e
vgf-lib b21091b9d81efeea582ae9e0c21a4684d7aa8954
scenario-runner e7481c62116f8663b8aafc83ee8fdd563e6253cb
argparse 3eda91b2e1ce7d569f84ba295507c4cd8fd96910
json 9cca280a4d0ccf0c08f47a99aa71d1b0e52f8d03
SPIRV-Headers 8c5559c134abcf432ec59db842404087b9906c1a
SPIRV-Tools 605a0154c7743ed4239c0eb7f3c61f17ffde4fd0
glslang 275822a6261ee689aadb1da5f09a0ec2f058685c
```

The first CMake configuration also downloads pinned `stb_image.h` and `stb_image_write.h` headers. Keep internet access available until configuration finishes.

Save the following configuration as `CMakeLists.txt`. It links `nx-conv2d` against `ScenarioRunnerLib`:

```cmake
cmake_minimum_required(VERSION 3.25)
project(nx-conv2d LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(ARGPARSE_PATH "${CMAKE_SOURCE_DIR}/third_party/argparse" CACHE PATH "" FORCE)
set(JSON_PATH "${CMAKE_SOURCE_DIR}/third_party/json" CACHE PATH "" FORCE)
set(VULKAN_HEADERS_PATH "${CMAKE_SOURCE_DIR}/third_party/Vulkan-Headers" CACHE PATH "" FORCE)
set(SPIRV_HEADERS_PATH "${CMAKE_SOURCE_DIR}/third_party/SPIRV-Headers" CACHE PATH "" FORCE)
set(SPIRV_TOOLS_PATH "${CMAKE_SOURCE_DIR}/third_party/SPIRV-Tools" CACHE PATH "" FORCE)
set(GLSLANG_PATH "${CMAKE_SOURCE_DIR}/third_party/glslang" CACHE PATH "" FORCE)
set(ML_SDK_VGF_LIB_PATH "${CMAKE_SOURCE_DIR}/third_party/vgf-lib" CACHE PATH "" FORCE)
set(FLATBUFFERS_PATH "${CMAKE_SOURCE_DIR}/third_party/flatbuffers" CACHE PATH "" FORCE)
set(SPIRV_SKIP_EXECUTABLES ON CACHE BOOL "" FORCE)
set(ENABLE_GLSLANG_BINARIES OFF CACHE BOOL "" FORCE)

add_subdirectory(third_party/scenario-runner)

add_executable(nx-conv2d main.cpp)
target_include_directories(nx-conv2d PRIVATE third_party/scenario-runner/src)
target_link_libraries(nx-conv2d PRIVATE ScenarioRunnerLib)
target_link_options(nx-conv2d PRIVATE
    "-Wl,-z,max-page-size=16384"
    "$<$<CONFIG:Release>:-Wl,--strip-all>"
)
```

Build the executable with the `ANDROID_NDK_HOME` value that you set earlier. This configuration targets Arm64 and Android API 35.

```bash
cmake -S . -B build/android -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-35 -DCMAKE_BUILD_TYPE=Release
cmake --build build/android --target nx-conv2d -j 8
```

The successful validated build ends with:

```output
[309/309] Linking CXX executable nx-conv2d
```

The task count can differ. Confirm that `build/android/nx-conv2d` exists before continuing.

Copy the executable, VGF, and input to the phone. The filter, bias, and zero points travel inside `conv2d.vgf`.

```bash
remote=/data/local/tmp/nx-101-conv2d
adb -s "$serial" shell mkdir -p "$remote"
adb -s "$serial" push build/android/nx-conv2d conv2d.vgf input.npy "$remote/"
adb -s "$serial" shell chmod 755 "$remote/nx-conv2d"
adb -s "$serial" shell "test -x '$remote/nx-conv2d' -a -s '$remote/conv2d.vgf' -a -s '$remote/input.npy' && echo 'Device files ready'"
```

The expected final line is:

```output
Device files ready
```

## Run on the phone and check the output

### Run with default GPU settings

{{% notice Note %}}
**Dynamic Voltage and Frequency Scaling (DVFS)** adjusts supply voltage and clock frequency to match demand. Even with the same input and warm-up, the phone can select different frequencies from one run to the next. This can change the time per Conv2D and the resulting effective TOPS.
{{% /notice %}}


Run the benchmark once with the default GPU settings. Save both the console output and the detailed GPU timestamp profile:

```bash
run=default-1
adb -s "$serial" shell "cd '$remote' && ./nx-conv2d" | tee "$run.txt"
adb -s "$serial" pull "$remote/profile.json" "$run.json"
```

Output from one of the median default-setting runs on the test device was:

```output
Median GPU ms/Conv2D: 0.6070
Effective TOPS: 22.11
```

The test phone also printed device-specific linker warnings before these two lines. The benchmark still exited successfully and passed the output check. If you see similar warnings, use the numerical check in the next section to decide whether the run is valid.

The exact values can vary with temperature, firmware, background activity, and DVFS state.

### Verify correctness

Save the CPU reference below as `check.py`. With every weight equal to one, each output is the INT32 sum of the 5×5×128 input window. All 256 output channels share that sum. The check compares the shape, type, and every output element.

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

x = np.load("input.npy")
channel_sums = x.sum(axis=-1, dtype=np.int32)
windows = sliding_window_view(channel_sums, (5, 5), axis=(1, 2))
window_sums = windows.sum(axis=(-2, -1), dtype=np.int32)
reference = np.broadcast_to(window_sums[..., None], (1, 512, 16, 256))

output = np.load("output.npy")
assert output.dtype == np.int32
np.testing.assert_array_equal(output, reference)
print(f"PASS: {output.size:,} INT32 outputs")
```

Copy the output back to the host and run the check.

```bash
adb -s "$serial" pull "$remote/output.npy" .
.venv/bin/python check.py
```

A passing run prints the following line.

```output
PASS: 2,097,152 INT32 outputs
```

Repeat the benchmark and output check with `run=default-2` and `run=default-3`. Use the middle of the three effective TOPS values as the median. Do not reuse an `output.npy` file after a failed benchmark run.

### Observe clock behavior with Perfetto

Perfetto can show whether the relevant clocks remained stable during a run. Capture a separate diagnostic run so that tracing overhead does not affect the three values used for the throughput median:

```bash
run=default-trace
trace="/data/misc/perfetto-traces/nx-$run.pftrace"
adb -s "$serial" shell perfetto -t 8s -b 8mb -o "$trace" \
  power/gpu_frequency power/clock_set_rate &
capture_pid=$!
sleep 1
adb -s "$serial" shell "cd '$remote' && ./nx-conv2d"
wait "$capture_pid"
adb -s "$serial" pull "$trace" "$run.pftrace"
```

Open `default-trace.pftrace` in the [Perfetto UI](https://ui.perfetto.dev/) and inspect the available GPU and accelerator frequency tracks during the period of sustained activity. On the test phone, the `gpu2 cur Frequency` track reached 1,296 MHz during the default-setting trace. Track names and units can differ on another phone.

This trace does not contain markers for the exact 31 timed batches. Use it to observe qualitative clock behavior, not to calculate a percentage of theoretical peak. A peak-efficiency claim requires a frequency measurement synchronized to the exact GPU timestamp interval.

### Try a higher performance setting

The test phone lets you request a higher GPU performance setting for 30 seconds. This gives you a useful comparison with the default settings.

Check whether the phone provides the performance setting:

```bash
adb -s "$serial" shell service check perfmanager
```

The test phone reports:

```output
Service perfmanager: found
```

{{% notice Note %}}
Other phones might use different performance controls. If the check reports that the service isn't found, continue with the default-setting result.
{{% /notice %}}

Request **1,593.6 MHz** for both GPU TOP and CORE, then run the benchmark before the 30-second request expires. GPU TOP, GPU CORE, and the neural accelerator use different clock domains.

```bash
run=request-1
max_hz=1593600000
adb -s "$serial" shell service call perfmanager 1 i32 0 i32 30000 i32 8 \
  i32 513 i32 "$max_hz" i32 512 i32 "$max_hz" \
  i32 511 i32 "$max_hz" i32 510 i32 "$max_hz"
adb -s "$serial" shell "cd '$remote' && ./nx-conv2d" | tee "$run.txt"
adb -s "$serial" pull "$remote/profile.json" "$run.json"
```

The performance request prints a short `Result: Parcel(...)` response before the benchmark starts. The value in this response can change between requests. Use the benchmark output and numerical check to confirm the run.

[Check the output](#verify-correctness) after each run. Repeat the frequency request and benchmark with `run=request-2` and `run=request-3`. Let each request expire before you return to the default settings.

Output from the median higher-performance run on the test phone was:

```output
Median GPU ms/Conv2D: 0.4012
Effective TOPS: 33.45
```

A separate trace with this setting showed `gpu0` and `gpu1` reaching 1,593 MHz and `gpu2` reaching 2,198 MHz. These observations confirm that the phone changed performance state, but they are not synchronized measurements of the exact benchmark interval.

### Compare the results

The following results use the same executable, graph, and input on an NX-capable test phone. All six runs passed the output check.

| GPU setting | Run | Effective TOPS |
| --- | ---: | ---: |
| Default DVFS | 1 | 19.94 |
| Default DVFS | 2 | 26.84 |
| Default DVFS | 3 | 22.11 |
| Higher performance request | 1 | 33.45 |
| Higher performance request | 2 | 33.43 |
| Higher performance request | 3 | 33.45 |

The default-setting median is 22.11 effective TOPS. The higher-performance median is 33.45 effective TOPS.

```text
Throughput increase = (33.45 / 22.11 - 1) × 100
                    ≈ 51.3%
```

The result remains specific to the tested phone, software, thermal state, and graph.

## Interpret the result

For this graph, each of the `512 × 16 × 256` output values takes `5 × 5 × 128` multiply-accumulates. Counting the multiply and add as two mathematical operations per MAC gives 13,421,772,800 operations per Conv2D.

```text
Effective TOPS = operations per Conv2D / (GPU ms per Conv2D × 10⁹)
               = 13,421,772,800 / (0.4012 × 10⁹)
               ≈ 33.45
```

The numerator describes the mathematical work in a direct Conv2D. It is not a hardware instruction count, so report the result as effective TOPS.

### Why is the result higher than the 1 GHz example?

The [theoretical calculation](../1-theoretical-nx-peak-performance/) gives 16.384 TOPS for an illustrative configuration of eight neural accelerators at a 1 GHz reference clock. A measured result can be higher or lower because a real phone can have a different accelerator configuration and operating frequency.

The performance request changes GPU TOP and CORE settings, not the neural accelerator clock directly. To calculate a percentage of theoretical peak, you would need the neural accelerator frequency and accelerator count for the same timed interval.

### How can we know it's NX doing the actual work?

To check, capture the benchmark in Streamline and look for the `NE_CE_OP_CONV2D` counter increasing while it runs. Follow [Profile Arm Neural Technology workloads with the Arm Streamline GUI](/learning-paths/mobile-graphics-and-gaming/streamline-nx/) to set up the capture. An increasing Conv2D operation counter is stronger evidence than extension support alone that the graph used the neural accelerator convolution unit.

## Full main.cpp

Copy this complete file into `main.cpp` next to `CMakeLists.txt`.

```cpp
#include "scenario.hpp"
#include <nlohmann/json.hpp>

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <vector>

using namespace mlsdk::scenariorunner;

void addTensor(Context &ctx, DataManager &data, const char *name,
               std::vector<int64_t> shape, vk::Format format, const char *file = nullptr) {
    Guid id(name);
    TensorInfo info{};
    info.debugName = name;
    info.shape = shape;
    info.format = format;
    data.createTensor(id, info);
    auto &tensor = data.getTensorMut(id);
    tensor.setup(ctx);
    tensor.allocateMemory(ctx);
    if (file) {
        TensorDesc input(id, name, shape, ShaderAccessType::ReadOnly);
        input.src = file;
        tensor.fillFromDescription(ctx, input);
    }
}

void printThroughput(const char *file, int samples, int dispatches, unsigned validBits) {
    std::ifstream stream(file);
    const auto profile = nlohmann::json::parse(stream);
    const auto &rows = profile.at("Timestamps");
    if (rows.size() != static_cast<size_t>(samples * dispatches))
        throw std::runtime_error("Incomplete GPU timestamp profile");

    const uint64_t mask = UINT64_MAX >> (64 - validBits);
    std::vector<double> perGraphMs;
    for (int i = 0; i < samples; ++i) {
        const auto &first = rows.at(i * dispatches);
        const auto &last = rows.at((i + 1) * dispatches - 1);
        const auto start = first.at("Cycle count before command").get<uint64_t>();
        const auto end = last.at("Cycle count after command").get<uint64_t>();
        const auto ticks = (end - start) & mask;
        const double nsPerTick = first.at("Timestamp Period").get<double>();
        if (!ticks || nsPerTick <= 0)
            throw std::runtime_error("Invalid GPU timestamp interval");
        perGraphMs.push_back(ticks * nsPerTick / 1e6 / dispatches);
    }
    std::sort(perGraphMs.begin(), perGraphMs.end());
    const double ms = perGraphMs.at(samples / 2);
    constexpr double ops = 2.0 * 512 * 16 * 256 * 5 * 5 * 128;
    std::cout << std::fixed << std::setprecision(4) << "Median GPU ms/Conv2D: " << ms
              << std::setprecision(2) << "\nEffective TOPS: " << ops / (ms * 1e9) << '\n';
}

int main() try {
    ScenarioOptions options;
    Context ctx(options, FamilyQueue::Compute);
    DataManager data;
    Compute graph(ctx);
    addTensor(ctx, data, "input",  {1, 516, 20, 128}, vk::Format::eR8Sint, "input.npy");
    addTensor(ctx, data, "output", {1, 512, 16, 256}, vk::Format::eR32Sint);

    data.createVgfView(Guid("conv"), "conv2d.vgf");
    const auto &vgf = data.getVgfView(Guid("conv"));
    if (vgf.getNumSegments() != 1 || vgf.getSegmentType(0) != ModuleType::GRAPH)
        throw std::runtime_error("Expected one VGF graph segment");
    const auto tensor = vk::DescriptorType::eTensorARM;
    auto bindings = vgf.resolveBindings(0, data, {
        {0, 0, Guid("input"),  std::nullopt, tensor},
        {0, 1, Guid("output"), std::nullopt, tensor}
    });
    graph.createPipeline({"conv", bindings, nullptr}, 0, vgf, data, false, {});

    const auto queue = ctx.physicalDevice().getQueueFamilyProperties().at(ctx.familyQueueIdx());
    if (!queue.timestampValidBits)
        throw std::runtime_error("The selected queue does not support GPU timestamps");

    constexpr int dispatches = 32, samples = 31;
    graph.setupQueryPool(2 * dispatches);
    for (int i = 0; i < dispatches; ++i) {
        graph.registerWriteTimestamp(2 * i, vk::PipelineStageFlagBits2::eAllCommands);
        graph.registerPipelineFenced(data, bindings, nullptr, 0, true);
        graph.registerWriteTimestamp(2 * i + 1, vk::PipelineStageFlagBits2::eAllCommands);
    }
    const auto warmUntil = std::chrono::steady_clock::now() + std::chrono::seconds(2);
    do {
        graph.submitAndWaitOnFence();
    } while (std::chrono::steady_clock::now() < warmUntil);

    for (int i = 0; i < samples; ++i) {
        graph.submitAndWaitOnFence();
        graph.writeProfilingFile("profile.json", i, samples);
    }
    data.getTensor(Guid("output")).store(ctx, "output.npy");
    printThroughput("profile.json", samples, dispatches, queue.timestampValidBits);
    return 0;
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
```

## What you've accomplished and what's next

You've converted and deployed a dense INT8 Conv2D graph, validated every INT32 output element, measured effective throughput, and compared two controlled GPU settings on the tested device.

Next, you'll relate this operator-level result to the frame-time and image-quality measurements that matter in a complete neural graphics application.
