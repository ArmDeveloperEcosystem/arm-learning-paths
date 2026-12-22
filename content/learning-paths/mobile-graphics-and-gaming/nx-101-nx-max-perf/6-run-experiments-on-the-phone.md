---
title: Running experiments on the phone
weight: 7
draft: true
layout: learningpathall
---

In this experiment, our goal is to see how fast your phone’s NX accelerator can run a dense INT8 Conv2D. We’ll measure throughput, check the output, and explore how clock frequency affects performance.

On a Xiaomi 18 Fold (XRING O3), the median run with default GPU settings reached **19.93 TOPS at an average NX frequency of 1,296 MHz**. When we requested the highest GPU TOP and CORE frequencies, the median run reached **32.91 TOPS at an average NX frequency of 2,198 MHz**.

We’ll follow the same TOSA → VGF → Vulkan workflow as the MatMul tutorial. If this is your first data graph, you can start with [Run an INT8 MatMul graph on Mali G2-Ultra NX](../../nx-101/).

## Set up the experiment

Use Git, CMake 3.25 or later, Ninja, the Android NDK, and ADB. The host commands below use a Bash-compatible shell and Python 3.9–3.12. This run used Python 3.9.6 on macOS.

Create a working directory and install the Model Converter and NumPy in a virtual environment. Save each file below in this directory.

```bash
mkdir -p nx-conv2d
cd nx-conv2d
python3 -m venv .venv
.venv/bin/python -m pip install 'ai-ml-sdk-model-converter==0.10.0' 'numpy==2.0.2'
```

Enable USB debugging on the phone. Run `adb devices -l`, then replace `YOUR_DEVICE_SERIAL` with the serial number marked `device`. The native driver must report all three extensions.

```bash
serial=YOUR_DEVICE_SERIAL
adb -s "$serial" shell cmd gpu vkjson |
  grep -E '"extensionName".*"VK_ARM_(tensors|data_graph|data_graph_instruction_set_tosa)"'
```

## Create the TOSA graph and convert it to VGF

For the inputs and attributes of `CONV2D`, see section 2.3.3 of the [TOSA 1.0 specification](https://www.mlplatform.org/tosa/tosa_spec_1_0_2.html).

The graph has one operator. For each of the 256 output channels, `tosa.conv2d` slides a 5×5 filter across the input. It reads signed INT8 input and filter values, accumulates into INT32 and uses zero bias, no padding, unit stride, and unit dilation. The `dense<1>` literal sets every INT8 filter coefficient to one. Save the graph as `conv2d.mlir`.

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
```

## Measure a batch of graph dispatches in C++

Save the [full C++ source at the end of this chapter](#full-maincpp) as `main.cpp`. As in the MatMul example, `Context` opens the Vulkan device, `DataManager` holds the tensors and VGF, and `Compute` creates the pipeline. The benchmark creates the pipeline once and registers a batch of 32 Conv2D dispatches. Each dispatch writes the same output tensor, so it enables the resource-reuse barrier.

```cpp
constexpr int dispatches = 32, samples = 31;
graph.setupQueryPool(2 * dispatches);
for (int i = 0; i < dispatches; ++i) {
    graph.registerWriteTimestamp(2 * i, vk::PipelineStageFlagBits2::eAllCommands);
    graph.registerPipelineFenced(data, bindings, nullptr, 0, /*implicitBarriers=*/true);
    graph.registerWriteTimestamp(2 * i + 1, vk::PipelineStageFlagBits2::eAllCommands);
}
```

After a two-second warm-up, the app measures **31 batches of 32 Conv2D dispatches** (992 executions). For each batch, it divides the time between the first and last GPU timestamps by 32. It then takes the median of the 31 per-Conv2D times.

The GPU interval includes the dispatches and their barriers. Pipeline creation, uploads, CPU submission, output readback, and the correctness check happen outside that interval.

## Build and deploy to Android

Save the two files below next to `main.cpp`. The `fetch.sh` script fetches the same pinned dependencies as the MatMul walkthrough. The `CMakeLists.txt` file links `nx-conv2d` against `ScenarioRunnerLib`. [MatMul build instructions](../../nx-101/5-build-application/)

<details>
<summary>Show fetch.sh</summary>

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

# Pin the upstream C++ sources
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

</details>

<details>
<summary>Show CMakeLists.txt</summary>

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

# Link the upstream C++ library into our small application.
add_executable(nx-conv2d main.cpp)
target_include_directories(nx-conv2d PRIVATE third_party/scenario-runner/src)
target_link_libraries(nx-conv2d PRIVATE ScenarioRunnerLib)
target_link_options(nx-conv2d PRIVATE
    "-Wl,-z,max-page-size=16384"
    "$<$<CONFIG:Release>:-Wl,--strip-all>"
)
```

</details>

Set `ANDROID_NDK_HOME` to your installed NDK directory, then build the executable. This example was built with NDK 28.2.13676358, targeting Arm64 and Android API 35.

```bash
export ANDROID_NDK_HOME=/path/to/your/android-ndk
bash fetch.sh
cmake -S . -B build/android -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-35 -DCMAKE_BUILD_TYPE=Release
cmake --build build/android --target nx-conv2d -j 8
```

Copy the executable, VGF and input to the phone. The filter travels inside `conv2d.vgf`.

```bash
remote=/data/local/tmp/nx-101-conv2d
adb -s "$serial" shell mkdir -p "$remote"
adb -s "$serial" push build/android/nx-conv2d conv2d.vgf input.npy "$remote/"
adb -s "$serial" shell chmod 755 "$remote/nx-conv2d"
```

## Run on the phone and check the output

### Run with default GPU settings

{{% notice Note %}}
**DVFS** stands for **Dynamic Voltage and Frequency Scaling**. The phone adjusts the GPU's supply voltage and clock frequency to match the workload. Under light loads, it can lower both to save power. As demand increases, it can raise the frequency and supply voltage to improve performance.
{{% /notice %}}

Let's start with DVFS enabled. Even with the same input and warm-up, the GPU can run at different frequencies from one run to the next. This can change the measured time per Conv2D and the resulting TOPS.

For an optional test run, use the following command. It reports GPU time and TOPS without recording the NX frequency. Skip this run when calculating the median.

```bash
adb -s "$serial" shell "cd '$remote' && ./nx-conv2d"
```

#### Use Perfetto to measure NX frequency

Run these commands in the same host shell to capture the first of three runs with default GPU settings. Increase the eight-second trace duration if the benchmark takes longer.

```bash
run=default-1
trace="/data/misc/perfetto-traces/nx-$run.pftrace"
adb -s "$serial" shell perfetto -t 8s -b 8mb -o "$trace" \
  power/gpu_frequency power/clock_set_rate &
capture_pid=$!
sleep 1
adb -s "$serial" shell "cd '$remote' && ./nx-conv2d"
wait "$capture_pid"
adb -s "$serial" pull "$trace" "$run.pftrace"
adb -s "$serial" pull "$remote/profile.json" "$run.json"
```

Open `default-1.pftrace` in the [Perfetto UI](https://ui.perfetto.dev/) and find the `gpu2 cur Frequency` track. On the Xiaomi 18 Fold (XRING O3), this track shows the NX clock in MHz. The track name can vary by device. To estimate the average NX frequency, weight each sample by the time it covers during the 31 timed batches. Exclude the two-second warm-up and gaps between batches.

#### Verify correctness

Save the CPU reference below as `check.py`. With every weight equal to one, each output is the INT32 sum of the 5×5×128 input window. All 256 output channels share that sum. The check compares the shape, type, and every output element.

```python
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

x = np.load("input.npy")
# Every filter coefficient is 1, so each output channel has the same window sum.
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

Repeat the Perfetto capture and output check twice more with `run=default-2` and `run=default-3`. Report the median of the three TOPS values together with the average NX frequency from that same run.

### Request a fixed GPU frequency on Xiaomi XRING O3

To reduce variation between runs, use the following ADB command to request **1,593.6 MHz** for both GPU TOP and CORE. It sets the minimum and maximum frequency targets to the same value for **30 seconds** (`30000` milliseconds). We tested this command on Xiaomi XRING O3 firmware `OS4.0.26.0.XPNCNXM` and `OS4.0.31.0.XPNCNXM`. Other devices and firmware versions can use different performance controls.

Use the same `serial` and `remote` values as before. Start Perfetto first, then request the GPU frequencies immediately before launching the benchmark.

```bash
run=request-1
trace="/data/misc/perfetto-traces/nx-$run.pftrace"
adb -s "$serial" shell perfetto -t 8s -b 8mb -o "$trace" \
  power/gpu_frequency power/clock_set_rate &
capture_pid=$!
sleep 1

max_hz=1593600000
adb -s "$serial" shell service call perfmanager 1 i32 0 i32 30000 i32 8 \
  i32 513 i32 "$max_hz" i32 512 i32 "$max_hz" \
  i32 511 i32 "$max_hz" i32 510 i32 "$max_hz"
adb -s "$serial" shell "cd '$remote' && ./nx-conv2d"
wait "$capture_pid"
adb -s "$serial" pull "$trace" "$run.pftrace"
adb -s "$serial" pull "$remote/profile.json" "$run.json"
```

[Check the output](#verify-correctness) after each run. Repeat the entire capture and frequency request with `run=request-2` and `run=request-3`. Report the median TOPS and the corresponding average NX frequency as you did for the default settings. Let the 30-second request expire before returning to default settings.

The following output comes from the second run with the highest GPU TOP and CORE frequencies requested. The NX clock averaged **2,198 MHz** during the timed batches.

```output
Median GPU ms/Conv2D: 0.4078
Measured TOPS: 32.91
```

### Compare the two performance settings

We ran the same executable, graph, and input on a Xiaomi 18 Fold (XRING O3) with [Arm Mali G2-Ultra NX](https://www.arm.com/products/silicon-ip-multimedia/gpu/mali-g2-ultra-nx) and firmware `OS4.0.31.0.XPNCNXM`. All six runs passed the output check.

The table pairs each throughput result with the average NX frequency from the same Perfetto capture. The 1,593.6 MHz request applies to GPU TOP and CORE, which use different clocks from NX.

| GPU setting | Run | Measured TOPS | Average NX frequency (`gpu2`, MHz) |
| --- | ---: | ---: | ---: |
| Default DVFS | 1 | 22.15 | 1,440 |
| Default DVFS | 2 | 19.93 | 1,296 |
| Default DVFS | 3 | 19.93 | 1,296 |
| Highest GPU TOP and CORE frequencies requested | 1 | 33.36 | 2,198 |
| Highest GPU TOP and CORE frequencies requested | 2 | 32.91 | 2,198 |
| Highest GPU TOP and CORE frequencies requested | 3 | 32.67 | 2,198 |

## Interpret the result

For this graph, each of the `512 × 16 × 256` output values takes `5 × 5 × 128` multiply-accumulates. Counting the multiply and add as two operations per MAC gives **13,421,772,800 operations per Conv2D**.

In the second run with the highest GPU frequencies requested, the median GPU time was 0.4078 ms per Conv2D at an average NX frequency of 2,198 MHz.

```text
Measured TOPS = operations per Conv2D / (GPU ms per Conv2D × 10⁹)
              = 13,421,772,800 / (0.4078 × 10⁹) ≈ 32.91
```

### Why can measured throughput exceed the 1 GHz example?

The [theoretical peak calculation](../1-theoretical-nx-peak-performance/) gives **16.384 TOPS at 1 GHz** for eight NX cores. At the observed average NX frequency of **2,198 MHz**, the same formula gives a theoretical peak of **36.01 TOPS**. The measured **32.91 TOPS** achieved **91.4%** of the theoretical peak.

### How can we know it's NX doing the actual work?
In a separate profiling run, all eight NX cores showed activity, and the `NE_CE_OP_CONV2D` counter increased during the benchmark. We’ll cover how to profile NX workloads and interpret hardware counters in a future Learning Path.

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

// Read the SDK's timestamp pairs after timing is complete.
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
    const double ms = perGraphMs.at(samples / 2);  // 31 samples, so the median is one sample.
    constexpr double ops = 2.0 * 512 * 16 * 256 * 5 * 5 * 128;
    std::cout << std::fixed << std::setprecision(4) << "Median GPU ms/Conv2D: " << ms
              << std::setprecision(2) << "\nMeasured TOPS: " << ops / (ms * 1e9) << '\n';
}

int main() try {
    ScenarioOptions options;
    Context ctx(options, FamilyQueue::Compute);
    DataManager data;
    Compute graph(ctx);
    addTensor(ctx, data, "input",  {1, 516, 20, 128}, vk::Format::eR8Sint, "input.npy");
    addTensor(ctx, data, "output", {1, 512, 16, 256}, vk::Format::eR32Sint);

    // VGF segment 0 takes the input at binding 0 and writes the output at binding 1.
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

    // Register the batch once. Each dispatch reuses the same output tensor.
    constexpr int dispatches = 32, samples = 31;
    graph.setupQueryPool(2 * dispatches);
    for (int i = 0; i < dispatches; ++i) {
        graph.registerWriteTimestamp(2 * i, vk::PipelineStageFlagBits2::eAllCommands);
        graph.registerPipelineFenced(data, bindings, nullptr, 0, /*implicitBarriers=*/true);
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
