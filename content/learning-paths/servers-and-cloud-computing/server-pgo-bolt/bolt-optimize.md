---
title: Use a branch profile to optimize the linked binary
description: Collect BRBE samples from the NGINX CSIR-PGO binary with perf, verify the recording, and use perf2bolt and LLVM BOLT to optimize it.
weight: 6

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## How BOLT uses branch data to rearrange NGINX code

BOLT reorders the functions and basic blocks of a linked binary to match runtime control flow. Use the context-sensitive Intermediate Representation Profile-Guided Optimization (CSIR-PGO) binary from the previous step. Collect a Branch Record Buffer Extension (BRBE) profile with `perf`. Then, convert it with `perf2bolt` and run `llvm-bolt` to produce the optimized server binary.

## Collect a BRBE branch profile

Start the CSIR-PGO server under `perf record`. The `-e cycles:u` event samples user-space cycles. The `-j any,u` flag activates BRBE and captures user-space branch stacks:

```bash
perf record -e cycles:u -j any,u -o prof/brbe.data -- \
    out/nginx.csir-opt -p "$HOME/work/run/" -c "$HOME/work/run/nginx.conf" > brbe.log 2>&1 &
recorder=$!
```

Because NGINX runs as a child of `perf`, the shell PID that's stored in `$recorder` belongs to `perf`, not NGINX. Use the PID file that NGINX writes to stop the server.

Wait for the server to accept connections, then run the workload:

```bash
curl -fsS --retry 5 --retry-connrefused --retry-delay 1 "$url"
hey -n "$requests" -c 10 "$url"
```

Stop NGINX and wait for `perf` to finish writing the recording:

```bash
kill -QUIT "$(cat run/logs/nginx.pid)"
wait "$recorder"
```

## Verify the branch stack recording

Display the first branch entry from the NGINX recording:

```bash
perf script -i prof/brbe.data -F brstack | awk 'NF {print $1; exit}'
```

Look for two addresses that are separated by a slash, as in the BRBE test during setup.

The output is similar to:

```output
0xe06b7cf80478/0xe06b7cf80488/P/-/-/246/COND/-
```

## Optimize with LLVM BOLT

Convert the recording to the BOLT format with `perf2bolt`. Pass the same binary that you profiled:

```bash
perf2bolt -p prof/brbe.data -o prof/brbe.fdata out/nginx.csir-opt
```

Run `llvm-bolt` to produce the optimized binary. The `--dyno-stats` flag reports the layout changes that BOLT made:

```bash
llvm-bolt out/nginx.csir-opt -o out/nginx.bolt --data prof/brbe.fdata \
    -reorder-blocks=ext-tsp -reorder-functions=hfsort \
    -split-functions -split-all-cold -split-eh --dyno-stats
```

`-reorder-blocks=ext-tsp` and `-reorder-functions=hfsort` place hot code together in memory. `-split-functions`, `-split-all-cold`, and `-split-eh` move cold code and exception-handling frames out of the hot path, reducing instruction-cache pressure.

## Verify the BOLT-optimized binary

Confirm that the optimized binary reports the expected NGINX version:

```bash
out/nginx.bolt -v
```

The expected output is:

```output
nginx version: nginx/1.30.5
```

## What you've accomplished and what's next

You've collected a BRBE branch profile from the CSIR-PGO binary, converted it with `perf2bolt`, and produced a BOLT-optimized NGINX binary.

Next, you'll benchmark all four builds under identical conditions and compare throughput at each optimization stage.
