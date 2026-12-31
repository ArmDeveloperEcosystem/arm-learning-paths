---
title: Automate x86 to Arm migration with GitHub Copilot
weight: 5

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Open the project in VS Code

Open the cloned `docker-blog-arm-migration` directory in VS Code:

```bash
cd docker-blog-arm-migration
code .
```

Make sure the MCP_DOCKER server is running in VS Code (use **Extensions** > **MCP_DOCKER** > **Start Server** if needed).

This allows GitHub Copilot to invoke the configured MCP servers through the MCP Gateway.

## Provide migration instructions to GitHub Copilot

Open GitHub Copilot Chat in VS Code and paste the following prompt:

```text
Migrate this codebase from x86 to Arm64. Use the attached skills or load them
from the matching MCP resources or prompts. Run commands in the project shell.

1. Follow arm-container-inspect to check each Dockerfile base image for
   linux/arm64 support. Verify any replacement tag before changing the file.
2. Follow arm-migrate-ease-scan to run both the cpp and docker scanners on
   the local checkout. Save separate reports outside the project. Verify that
   the scans covered the C++ source and Dockerfile before editing.
3. Use knowledge_base_search to find Neon equivalents for AVX2 intrinsics.
   Check target CPU support and use compile-time constants for Neon lane indices.
4. Update compiler flags and dependencies for Arm64 compatibility.
5. Use the GitHub MCP Server to create a pull request describing the changes.
   Include the commands you ran and any validation steps still needed.
```

Copilot uses the Arm MCP Server for documentation and skill instructions. Copilot runs the image inspection and both scans in its terminal.

## Observe the migration workflow

Copilot now orchestrates the migration using the configured MCP servers. The workflow typically proceeds in several phases.

### Phase 1: Container Image analysis

Following `arm-container-inspect`, Copilot checks the manifest in its shell. With Docker Buildx, it can run the following command.

```bash
docker buildx imagetools inspect centos:6
```

If the manifest lacks `linux/arm64`, Copilot should verify a replacement tag before editing the Dockerfile.

### Phase 2: Scan the C++ source and Dockerfile

Copilot follows `arm-migrate-ease-scan` to run two scanners locally. Review both reports and check which files each scanner processed.

- **`cpp`** — Check `matrix_operations.cpp` for x86 intrinsics such as `_mm256_add_pd` and the x86-specific header `<immintrin.h>`.
- **`docker`** — Check that the scanner processed the Dockerfile. Inspect the compiler command for `-mavx2` even if the report doesn't flag it.

If either scan skipped the expected files, check the scan directory and rerun that scanner before making changes.

### Phase 3: Knowledge base lookup and refactoring code

For each x86 intrinsic found, Copilot queries the Arm MCP Server knowledge base:

```text
Searching knowledge base for: AVX2 to NEON intrinsic conversion
```

The Arm MCP knowledge base provides documented guidance on intrinsic mapping and architecture considerations.
Example mappings:

| x86 AVX2 Intrinsic | Arm Neon Equivalent |
|---------------------|---------------------|
| `_mm256_setzero_pd()` | Two `vdupq_n_f64(0.0)` operations |
| `_mm256_loadu_pd()` | Two `vld1q_f64()` loads |
| `_mm256_add_pd()` | Two `vaddq_f64()` operations |
| `_mm256_mul_pd()` | Two `vmulq_f64()` operations |

Because AVX2 operates on 256-bit vectors (four doubles) and Neon operates on 128-bit vectors (two doubles), Copilot adjusts:
  - Loop stride
  - Accumulation logic
  - Horizontal reduction pattern
  - 
The refactoring typically includes:
  - Guarding architecture-specific code with #ifdef __aarch64__
  - Replacing <immintrin.h> with <arm_neon.h> where appropriate
  - Updating compiler flags (for example replacing -mavx2)
  - Selecting an Arm-compatible base image such as ubuntu:22.04
  - Supporting multi-architecture builds using TARGETARCH
    
All proposed changes should be reviewed before merging.

### Phase 4: Pull request creation

Once modifications are complete, Copilot invokes the GitHub MCP Server to:
  - Create a branch
  - Commit changes
  - Open a pull request

The PR typically includes:
  - Updated Dockerfile
  - Refactored source files
  - A description of the changes
  - A summary of MCP calls and local commands used
  - Suggested validation steps for Arm hardware

You can see an example PR at [github.com/JoeStech/docker-blog-arm-migration/pull/1](https://github.com/JoeStech/docker-blog-arm-migration/pull/1).

## Summary of changes

After migration, you should see:

**Dockerfile updates**:
- Replaced `centos:6` with `ubuntu:22.04`
- Added `TARGETARCH` for multi-architecture builds
- Changed `-mavx2` to `-march=armv8-a+simd` for Arm builds

**Source code updates**:
- Added `#ifdef __aarch64__` architecture guards
- Replaced all `_mm256_*` AVX2 intrinsics with Neon equivalents (`vld1q_f64`, `vaddq_f64`, `vmulq_f64`)
- Adjusted loop strides from 4 (AVX2) to 2 (Neon)
- Rewrote horizontal reduction using Neon pair-wise addition

## What you've learned and what's next

You have:
- Provided migration instructions to GitHub Copilot
- Observed Copilot combine knowledge searches with local image inspection and source scans
- Reviewed the automated changes: container image updates, intrinsic mapping, and compiler flag adjustments
- Seen how the GitHub MCP Server creates a pull request with all migration changes

Next, you'll build and validate the migrated application on Arm64 hardware.
