---
title: Arm Cloud Migration Agent in GitHub Copilot
weight: 4

### FIXED, DO NOT MODIFY
layout: learningpathall
---
## The Arm Cloud Migration Agent

{{% notice Note %}} This section uses Visual Studio Code with GitHub Copilot. If you're using a different AI assistant, skip to the next section, where you'll configure the same migration workflow using other agentic systems.{{% /notice %}}

When migrating applications from x86 to Arm, you might encounter SIMD (Single Instruction, Multiple Data) code that is written using architecture-specific intrinsics. On x86 platforms, SIMD is commonly implemented with SSE, AVX, or AVX2 intrinsics, while Arm platforms use Neon and SVE intrinsics to provide similar vectorized capabilities. Updating this code manually can be time-consuming and challenging. By combining the Arm MCP Server with GitHub Copilot, you can create an Arm Cloud Migration Agent that automates much of this work and guides the AI assistant through a structured, architecture-aware migration of your codebase. GitHub Copilot supports two file formats for this: **prompt files** (`.prompt.md`) that reference an already-configured MCP server, and **agent files** (`.agent.md`) that create agents which can be assigned to issues directly in the GitHub interface.

This section walks through both approaches and uses them to migrate a sample x86 application with AVX2 SIMD code to Arm Neon.

## Sample x86 code with AVX2 intrinsics

{{% notice Note %}}You don't need to understand every detail of this code to follow the migration workflow. It's included to represent the kind of architecture-specific SIMD logic commonly found in real-world applications. {{% /notice %}}

The following example shows a matrix multiplication implementation using x86 AVX2 intrinsics. This is representative of performance-critical code found in compute benchmarks and scientific workloads. Copy this code into a file named `matrix_operations.cpp`:

```cpp
#include "matrix_operations.h"
#include <iostream>
#include <random>
#include <chrono>
#include <stdexcept>
#include <immintrin.h>  // AVX2 intrinsics

Matrix::Matrix(size_t r, size_t c) : rows(r), cols(c) {
    data.resize(rows, std::vector<double>(cols, 0.0));
}

void Matrix::randomize() {
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_real_distribution<> dis(0.0, 10.0);

    for (size_t i = 0; i < rows; i++) {
        for (size_t j = 0; j < cols; j++) {
            data[i][j] = dis(gen);
        }
    }
}

Matrix Matrix::multiply(const Matrix& other) const {
    if (cols != other.rows) {
        throw std::runtime_error("Invalid matrix dimensions for multiplication");
    }

    Matrix result(rows, other.cols);

    // x86-64 optimized using AVX2 for double-precision
    for (size_t i = 0; i < rows; i++) {
        for (size_t j = 0; j < other.cols; j++) {
            __m256d sum_vec = _mm256_setzero_pd();
            size_t k = 0;

            // Process 4 elements at a time with AVX2
            for (; k + 3 < cols; k += 4) {
                __m256d a_vec = _mm256_loadu_pd(&data[i][k]);
                __m256d b_vec = _mm256_set_pd(
                    other.data[k+3][j],
                    other.data[k+2][j],
                    other.data[k+1][j],
                    other.data[k][j]
                );
                sum_vec = _mm256_add_pd(sum_vec, _mm256_mul_pd(a_vec, b_vec));
            }

            // Horizontal add using AVX
            __m128d sum_high = _mm256_extractf128_pd(sum_vec, 1);
            __m128d sum_low = _mm256_castpd256_pd128(sum_vec);
            __m128d sum_128 = _mm_add_pd(sum_low, sum_high);

            double sum_arr[2];
            _mm_storeu_pd(sum_arr, sum_128);
            double sum = sum_arr[0] + sum_arr[1];

            // Handle remaining elements
            for (; k < cols; k++) {
                sum += data[i][k] * other.data[k][j];
            }

            result.data[i][j] = sum;
        }
    }

    return result;
}

double Matrix::sum() const {
    double total = 0.0;
    for (size_t i = 0; i < rows; i++) {
        for (size_t j = 0; j < cols; j++) {
            total += data[i][j];
        }
    }
    return total;
}

void benchmark_matrix_ops() {
    std::cout << "\n=== Matrix Multiplication Benchmark ===" << std::endl;

    const size_t size = 200;
    Matrix a(size, size);
    Matrix b(size, size);

    a.randomize();
    b.randomize();

    auto start = std::chrono::high_resolution_clock::now();
    Matrix c = a.multiply(b);
    auto end = std::chrono::high_resolution_clock::now();

    auto duration = std::chrono::duration_cast<std::chrono::milliseconds>(end - start);

    std::cout << "Matrix size: " << size << "x" << size << std::endl;
    std::cout << "Time: " << duration.count() << " ms" << std::endl;
    std::cout << "Result sum: " << c.sum() << std::endl;
}
```

Create the header file `matrix_operations.h`:

```cpp
#ifndef MATRIX_OPERATIONS_H
#define MATRIX_OPERATIONS_H

#include <vector>
#include <cstddef>

// Matrix class with x86 SSE2 optimizations
class Matrix {
private:
    std::vector<std::vector<double>> data;
    size_t rows;
    size_t cols;

public:
    Matrix(size_t r, size_t c);
    void randomize();
    Matrix multiply(const Matrix& other) const;
    double sum() const;

    size_t getRows() const { return rows; }
    size_t getCols() const { return cols; }
};

// Benchmark function
void benchmark_matrix_ops();

#endif // MATRIX_OPERATIONS_H
```

Create `main.cpp` to run the benchmark:

```cpp
#include "matrix_operations.h"
#include <iostream>

int main() {
    std::cout << "x86-64 AVX2 Matrix Operations Benchmark" << std::endl;
    std::cout << "========================================" << std::endl;

#if defined(__x86_64__) || defined(_M_X64)
    std::cout << "Running on x86-64 architecture with AVX2 optimizations" << std::endl;
#else
    #error "This code requires x86-64 architecture with AVX2 support"
#endif

    benchmark_matrix_ops();

    return 0;
}
```

## Prompt files vs. agent files

GitHub Copilot provides two ways to package persistent instructions for the AI assistant:

- **Prompt files** (`.prompt.md`) in `.github/prompts/` define reusable instructions. Invoke them with a slash command such as `/arm-migration`.
- **Agent files** (`.agent.md`) are stored in `.github/agents/` (or `~/.github/agents/` for global access) and create agents that can be assigned to issues directly in the GitHub interface. They are selected from the agent dropdown in the Copilot Chat window or when assigning an agent to an issue.

Both formats encode the same migration logic. Choose whichever fits your workflow.

## Option 1: Prompt file

Configure the Arm MCP Server in VS Code and enable terminal access for Copilot. Attach the skills as MCP resources or make them available locally.

Create the following prompt file at `.github/prompts/arm-migration.prompt.md`:
```markdown
---
agent: 'agent'
description: 'Scan a project and migrate to Arm architecture'
---

Migrate the local project from x86 to Arm. Identify the target CPU and build system.
Load each skill as needed from skill://<name>/SKILL.md, its same-named MCP prompt,
or a local skill file. Run the commands in your shell after checking prerequisites.

1. Use arm-container-inspect to verify linux/arm64 support for each base image tag.
2. Use arm-migrate-ease-scan with the appropriate language scanner. Keep reports
   outside the checkout and review the findings before changing files.
3. Use knowledge_base_search to check Arm guidance on dependencies and intrinsics.
   Verify versions and target CPU support before choosing replacements.
4. Update x86-specific flags and port AVX2 intrinsics to Neon for this example.
   Use compile-time constants for Neon lane indices.
5. Build and test on Arm if available. For assembly throughput estimates, load
   arm-assembly-analyze. Report changes, test results, and any unverified steps.
```

## Option 2: Agent file

Create `.github/agents/arm-migration-agent.agent.md` with the following front matter. After the closing `---` line, paste the instructions starting with “Migrate the local project”.

```yaml
---
name: arm-migration-agent
description: Migrate an x86 project to Arm using Arm documentation and skills
---
```

If you assign the agent to an issue on GitHub, configure the server, skills, and command-line prerequisites in the environment where the agent runs.

## Running the migration

With either the prompt file or agent file in place, invoke the migration workflow from GitHub Copilot chat.

If you're using the **prompt file**, type:

```text
/arm-migration
```

If you're using the **agent file**, select the `arm-migration-agent` from the agent dropdown in the Copilot Chat window, or assign it to an issue on GitHub.com using the agents panel dropdown.

![Selecting a custom agent from the dropdown in VS Code](select-custom-agent-vscode.png)

The assistant will:
   * Detect x86-specific intrinsics
   * Rewrite SIMD code using Neon
   * Remove architecture-specific build flags
   * Update container and dependency configurations as needed

## Verify the migration

After reviewing and accepting the changes, build and run the application on an Arm system:

```bash
g++ -O2 -o benchmark matrix_operations.cpp main.cpp -std=c++11
./benchmark
```

If everything works, the output is similar to:

```bash
ARM-Optimized Matrix Operations Benchmark
==========================================
Running on ARM64 architecture with NEON optimizations

=== Matrix Multiplication Benchmark ===
Matrix size: 200x200
Time: 12 ms
Result sum: 2.01203e+08
```

If compilation or runtime issues occur, feed the errors back to the AI assistant. This iterative loop allows the agent to refine the migration until the application is correct, performant, and Arm-native.

## What you've accomplished and what's next

In this section, you've created an Arm Cloud Migration Agent in GitHub Copilot using either a prompt file or an agent file that can be assigned to issues in the GitHub interface, and used it to perform a fully automated migration of x86 AVX2 SIMD code to Arm Neon. You've seen how structured instructions enable the assistant to analyze, transform, and verify architecture-specific code.

In the next section, you'll learn how to configure other agentic AI systems with the same migration workflow.
