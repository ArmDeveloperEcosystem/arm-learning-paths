---
title: Construct the MatMul application with Scenario Runner
weight: 6

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Prepare the C++ program

Save the [full C++ example](#full-source-code) as `main.cpp` in the `nx-101` project directory. The example uses the [Scenario Runner C++ library](https://github.com/arm/ai-ml-sdk-scenario-runner) to set up Vulkan, load the VGF model, and run the graph.

## Walk through the program

### Create the execution context

Create a Vulkan compute context, a resource manager, and a graph executor. These classes are declared in `scenario.hpp`:

```cpp
ScenarioOptions options;
Context ctx(options, FamilyQueue::Compute);
DataManager data;
Compute graph(ctx);
```

The objects have the following responsibilities:

| Class | Role |
|---|---|
| Context | Sets up and holds the Vulkan device environment: instance, device, and selected queue family. The phone’s driver is the underlying runtime. |
| DataManager | Keeps resources by ID: input and output tensors, buffers, images, and the VGF view of the data graph. |
| Compute | Creates the graph pipeline and session, binds resources, records commands, submits them, and handles synchronization. |

`DataManager` holds the graph description through the VGF view; `Compute` prepares and runs the graph.

### Create and populate the tensors

Create two input tensors and one output tensor with the `(1, 2, 2)` shape from the graph. `eR8Sint` represents the signed INT8 inputs; `eR32Sint` represents the INT32 result. Only the inputs are populated from files, because the graph writes the output.

`setup` creates the Vulkan tensor handle, and `allocateMemory` allocates and binds its storage. `fillFromDescription` reads the corresponding NumPy file from `argv[2]` or `argv[3]` and uploads the input:

```cpp
const char *names[] = {"a", "b", "result"};
for (int i = 0; i < 3; ++i) {
    TensorInfo info;
    info.debugName = names[i];
    info.shape = {1, 2, 2};
    info.format = i == 2 ? vk::Format::eR32Sint : vk::Format::eR8Sint;

    data.createTensor(Guid(names[i]), info);
    auto &tensor = data.getTensorMut(Guid(names[i]));
    tensor.setup(ctx);
    tensor.allocateMemory(ctx);
    if (i < 2) {
        TensorDesc input(Guid(names[i]), names[i], info.shape, ShaderAccessType::ReadOnly);
        input.src = argv[i + 2];
        tensor.fillFromDescription(ctx, input);
    }
}
```

### Load the VGF view

The VGF view loads the `matmul.vgf` file from `argv[1]` and exposes the graph information needed to bind tensors and create the Vulkan pipeline:

```cpp
data.createVgfView(Guid("matmul"), argv[1]);
const auto &vgf = data.getVgfView(Guid("matmul"));
```

### Bind the tensors to the graph

Connect the input tensors `a` and `b` and the output tensor `result` to descriptor set 0, bindings 0, 1, and 2. These slots must match the VGF graph’s metadata. `std::nullopt` leaves the optional level-of-detail value unspecified, and `resolveBindings` resolves the mapping for segment 0:

```cpp
const std::vector<TypedBinding> tensors = {
    {0, 0, Guid("a"), std::nullopt, vk::DescriptorType::eTensorARM},
    {0, 1, Guid("b"), std::nullopt, vk::DescriptorType::eTensorARM},
    {0, 2, Guid("result"), std::nullopt, vk::DescriptorType::eTensorARM},
};
auto bindings = vgf.resolveBindings(0, data, tensors);
```

### Create the pipeline and submit the graph

Create the pipeline and session for VGF segment 0. The `false` argument disables optional neural statistics collection. Record one dispatch with implicit barriers enabled, then submit it and wait for its fence before accessing the result:

```cpp
graph.createPipeline(Compute::PipelineCreateArguments{"matmul", bindings, nullptr}, 0, vgf, data, false, {});

graph.registerPipelineFenced(data, bindings, nullptr, 0, true);
graph.submitAndWaitOnFence();
```

### Save the result

Download the output tensor and write it to the NumPy file named by `argv[4]`. Waiting for the fence in the previous step ensures that graph execution finishes before this readback:

```cpp
data.getTensor(Guid("result")).store(ctx, argv[4]);
```

## Full source code

Save this complete program as `main.cpp`. It accepts four arguments: the VGF file, the two input files, and the output file. It rejects graphs that do not contain exactly one native data-graph segment and reports setup or execution exceptions on standard error:

```cpp
#include "scenario.hpp"

#include <iostream>
#include <optional>
#include <stdexcept>
#include <vector>

using namespace mlsdk::scenariorunner;

int main(int argc, char **argv) {
    if (argc != 5) {
        std::cerr << "usage: nx-101 matmul.vgf input_a.npy input_b.npy output.npy\n";
        return 2;
    }

    try {
        ScenarioOptions options;
        Context ctx(options, FamilyQueue::Compute);
        DataManager data;
        Compute graph(ctx);

        const char *names[] = {"a", "b", "result"};
        for (int i = 0; i < 3; ++i) {
            TensorInfo info;
            info.debugName = names[i];
            info.shape = {1, 2, 2};
            info.format = i == 2 ? vk::Format::eR32Sint : vk::Format::eR8Sint;

            data.createTensor(Guid(names[i]), info);
            auto &tensor = data.getTensorMut(Guid(names[i]));
            tensor.setup(ctx);
            tensor.allocateMemory(ctx);
            if (i < 2) {
                TensorDesc input(Guid(names[i]), names[i], info.shape, ShaderAccessType::ReadOnly);
                input.src = argv[i + 2];
                tensor.fillFromDescription(ctx, input);
            }
        }

        data.createVgfView(Guid("matmul"), argv[1]);
        const auto &vgf = data.getVgfView(Guid("matmul"));

        if (vgf.getNumSegments() != 1 || vgf.getSegmentType(0) != ModuleType::GRAPH)
            throw std::runtime_error("expected one VGF graph segment");

        const std::vector<TypedBinding> tensors = {
            {0, 0, Guid("a"), std::nullopt, vk::DescriptorType::eTensorARM},
            {0, 1, Guid("b"), std::nullopt, vk::DescriptorType::eTensorARM},
            {0, 2, Guid("result"), std::nullopt, vk::DescriptorType::eTensorARM},
        };
        auto bindings = vgf.resolveBindings(0, data, tensors);

        graph.createPipeline(Compute::PipelineCreateArguments{"matmul", bindings, nullptr}, 0, vgf, data, false, {});

        graph.registerPipelineFenced(data, bindings, nullptr, 0, true);
        graph.submitAndWaitOnFence();

        data.getTensor(Guid("result")).store(ctx, argv[4]);
        std::cout << "Wrote " << argv[4] << '\n';
        return 0;
    } catch (const std::exception &error) {
        std::cerr << "nx-101: " << error.what() << '\n';
        return 1;
    }
}
```

## What you've accomplished and what's next

You've defined the application’s resource setup, graph bindings, dispatch, and output readback. Next, fetch the pinned libraries and cross-compile the program for Android.
