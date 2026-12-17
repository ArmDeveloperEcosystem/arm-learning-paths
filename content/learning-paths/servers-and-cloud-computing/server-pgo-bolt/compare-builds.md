---
title: Measure what each optimization stage contributes
description: Benchmark the ThinLTO, IR-PGO, CSIR-PGO, and BOLT builds under identical conditions and compare throughput at each optimization stage.
weight: 7

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Benchmark NGINX builds with the same workload

Now that you have all four NGINX builds in `out/`, benchmark them back to back with the same workload. Then, measure what each optimization stage contributes.

Run the same workload three times per build. Keep background load constant between runs:

```bash
for binary in nginx.thinlto nginx.ir-opt nginx.csir-opt nginx.bolt; do
    printf '\n%s\n' "$binary"
    "out/$binary" -p "$HOME/work/run/" -c "$HOME/work/run/nginx.conf" &
    nginx_pid=$!
    if curl -fsS --retry 5 --retry-connrefused --retry-delay 1 "$url"; then
        for run in 1 2 3; do
            hey -n "$requests" -c 10 "$url" | tee "out/compare.${binary#nginx.}.$run.txt"
        done
    fi
    kill -QUIT "$nginx_pid" || break
    wait "$nginx_pid" || break
done
```

The loop starts each server once and saves each `hey` report to `out/compare.<build>.<run>.txt`. It then stops the server before starting the next build.

The loop stops if it can't signal the server or the server exits with an error.

## Interpret the benchmark results

For each build, sort the three `Requests/sec` values and print the median value. This reduces the effect of a single unusually fast or slow run:

```bash
for build in thinlto ir-opt csir-opt bolt; do
    awk '$1 == "Requests/sec:" {print $2}' out/compare."$build".{1,2,3}.txt |
        LC_ALL=C sort -n |
        awk -v build="$build" 'NR == 2 {median = $1}
            END {print build, (NR == 3 ? median : "Check the three reports")}'
done
```

Compare the ThinLTO median with the baseline in `out/hey.thinlto.txt`. The two values should be close. A large difference suggests background load on your system.

### NGINX throughput by build

To calculate the percentage change in throughput, use `(build median / ThinLTO median - 1) × 100`.

The following results were measured on an Arm AGI CPU system:

| Build | Median requests per second | Change from ThinLTO |
| --- | ---: | ---: |
| ThinLTO | 219,057.8058 | 0% |
| ThinLTO + IR-PGO | 227,734.2113 | +3.96% |
| ThinLTO + CSIR-PGO | 227,103.8366 | +3.67% |
| ThinLTO + CSIR-PGO + BOLT | 228,723.3427 | +4.41% |

Your numbers will differ.

Compare the values across the four builds:

- ThinLTO is the starting point. It applies cross-module inlining and optimization at link time but has no profile data.
- Intermediate Representation Profile-Guided Optimization (IR-PGO) gave the largest single improvement in this run, about 4% over ThinLTO. It uses execution-count data to guide inlining decisions and arrange frequently executed code together.
- Context-sensitive IR-PGO (CSIR-PGO) measured slightly below IR-PGO (+3.67% compared with +3.96%). This workload serves one fixed response, so there's little variation in calling context for CSIR-PGO to exploit. CSIR-PGO doesn't always outperform IR-PGO.
- BOLT reorders the hot functions and basic blocks of the binary to match the runtime control flow, reducing instruction-cache pressure. It operates after the compiler and gave the highest throughput here, about 0.7% above CSIR-PGO and 4.41% above ThinLTO.

Differences of less than about 1% between builds can fall within run-to-run variation, so treat the ordering of IR-PGO, CSIR-PGO, and BOLT as indicative rather than definitive. The magnitude of each improvement depends on the hardware, the LLVM version, and how well the training workload represents production traffic. For representatuve results on Arm Neoverse hardware, see the blog post [AArch64 Performance Left on the Table](https://community.arm.com/arm-community-blogs/b/tools-software-ides-blog/posts/aarch64-performance-left-on-the-table).

## Try other combinations

The ThinLTO, CSIR-PGO, and BOLT workflow is one path through the optimization space. If the extra CSIR-PGO training run isn't worth the build time for your workload, you can run ThinLTO, IR-PGO, BOLT directly. To do so, pass `out/nginx.ir-opt` as the input to `perf record`, `perf2bolt`, and `llvm-bolt`.

## What you've accomplished and what's next

You've built four NGINX binaries at increasing levels of optimization — ThinLTO, IR-PGO, CSIR-PGO, and BOLT. You've benchmarked each build under identical conditions and measured throughput at every stage.

You can extend the Learning Path workflow to measure the impact of compiler and post-link optimizations on Arm Linux for your own workloads. For an example, see the [optional extension of this workflow to PostgreSQL](/learning-paths/servers-and-cloud-computing/server-pgo-bolt/postgresql/).
