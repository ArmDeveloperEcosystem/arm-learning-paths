---
title: Build the program
weight: 7

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Build the program

### Fetch dependencies

Save the following script as `fetch.sh` in the `nx-101` project directory. It downloads the C++ dependencies at fixed revisions. Keep these revisions together: the example uses the Scenario Runner C++ interfaces from this pinned source set. The first CMake configuration also downloads pinned `stb_image.h` and `stb_image_write.h` headers, so keep internet access available through configuration.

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

Run the script from the project directory.

```bash
bash fetch.sh
```

The script is normally silent on success because the Git commands use quiet mode. If it reports a fetch failure, resolve it before configuring the build.

### Build the Android executable

Save the following configuration as `CMakeLists.txt` next to `main.cpp`. It defines the `nx-101` executable and links it with `ScenarioRunnerLib`.

```cmake
cmake_minimum_required(VERSION 3.25)
project(nx-101 LANGUAGES C CXX)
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

add_executable(nx-101 main.cpp)
target_include_directories(nx-101 PRIVATE third_party/scenario-runner/src)
target_link_libraries(nx-101 PRIVATE ScenarioRunnerLib)
target_link_options(nx-101 PRIVATE
    "-Wl,-z,max-page-size=16384"
    "$<$<CONFIG:Release>:-Wl,--strip-all>"
)
```

Save the following script as `build.sh` in `nx-101`. It looks for an NDK under your Android SDK directory (`ANDROID_SDK_ROOT` or `ANDROID_HOME`). To select a specific NDK installation or use an NDK installed separately, set `ANDROID_NDK_HOME` to the NDK directory.

```bash
#!/usr/bin/env bash
set -e

ANDROID_SDK_ROOT="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-$HOME/Library/Android/sdk}}"
if [[ -z "${ANDROID_NDK_HOME:-}" && -d "$ANDROID_SDK_ROOT/ndk" ]]; then
  ANDROID_NDK_HOME="$(find "$ANDROID_SDK_ROOT/ndk" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)"
fi
if [[ -z "${ANDROID_NDK_HOME:-}" || ! -f "$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" ]]; then
  echo "Set ANDROID_NDK_HOME to an installed Android NDK" >&2
  exit 1
fi
cmake -S . -B build/android -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-35 -DCMAKE_BUILD_TYPE=Release
cmake --build build/android --target nx-101 -j 8
cp build/android/nx-101 build/nx-101
echo "Built build/nx-101"
```

After fetching the dependencies, run the script from `nx-101`.

```bash
bash build.sh
```

The output is similar to this final portion of a successful build; the task count can differ:

```output
[309/309] Linking CXX executable nx-101
Built build/nx-101
```

The script creates the Android executable at `build/nx-101`. This confirms that the example compiles and links for Android; it does not prove that the phone’s driver can execute the graph.

## What you've accomplished and what's next

You've built an Android Arm64 executable from the pinned C++ dependencies. Next, deploy it with the VGF and input files, then run the numerical check on the phone’s result.
