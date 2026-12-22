---
title: Train and apply compiler profiles
description: Collect IR-PGO and CSIR-PGO profiles from NGINX training runs, merge and inspect each profile, and rebuild to produce two compiler-optimized binaries.
weight: 5

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## IR-PGO and CSIR-PGO

Intermediate representation profile-guided optimization (IR-PGO) adds instrumentation counters to LLVM IR before the optimization passes run. The counters record execution frequencies during a training run. Clang uses those frequencies in the optimized build to make better inlining, code layout, and branch-prediction decisions.

Context-sensitive IR-PGO (CSIR-PGO) adds a second instrumentation pass after inlining. The result is a profile that distinguishes execution counts from different calling contexts. That extra detail can improve optimization when the behavior of a function varies by call site. However, it doesn't guarantee better performance for every program.

## Collect an IR-PGO profile

Build the instrumented server. Pass `-fprofile-generate` through the `CC` override so that it applies to both compilation and linking. The `-B` flag forces a full rebuild:

```bash
make -C nginx -B -j "$(nproc)" \
    CC="clang -fprofile-generate=$HOME/work/prof/ir"
cp nginx/objs/nginx out/nginx.ir-instr
```

Start the instrumented server, run the training workload, and stop it:

```bash
out/nginx.ir-instr -p "$HOME/work/run/" -c "$HOME/work/run/nginx.conf" &
nginx_pid=$!
curl -fsS --retry 5 --retry-connrefused --retry-delay 1 "$url"
hey -n "$requests" -c 10 "$url"
kill -QUIT "$nginx_pid"
wait "$nginx_pid"
```
The `QUIT` signal lets NGINX finish in-flight requests before the profiling runtime flushes the raw profile data.

Merge the raw profiles and display the block counts for `ngx_http_process_request`:

```bash
llvm-profdata merge prof/ir -o prof/ir.profdata
llvm-profdata show --counts --function=ngx_http_process_request \
    prof/ir.profdata
```

The output is similar to:

```output
Counters:
  src/http/ngx_http_request.c;ngx_http_process_request_headers:
    Hash: 0x09ff76e42e706843
    Counters: 52
    Block counts: [0, 0, 0, 1000001, 1000001, 4000003, 0, 0, 4000002, 4000003, 0, 0, 0, 1000001, 0, 0, 1000001, 0, 0, 0, 0, 0, 1000001, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
  src/http/ngx_http_request.c;ngx_http_process_request_line:
    Hash: 0x09da8163be33167d
    Counters: 27
    Block counts: [0, 0, 0, 0, 0, 1000001, 0, 1000001, 1000001, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1000001, 1000001, 0, 0, 0, 0]
  ngx_http_process_request_uri:
    Hash: 0x0d329c89fb559a0a
    Counters: 11
    Block counts: [0, 1000001, 1000001, 0, 0, 0, 0, 0, 0, 0, 0]
  ngx_http_process_request:
    Hash: 0x0ae15a43ac976867
    Counters: 2
    Block counts: [1000001, 1015]
Instrumentation level: IR  entry_first = 0  instrument_loop_entries = 0
Functions shown: 4
Total functions: 1273
Maximum function count: 54000066
Maximum internal block count: 91000059
Total number of blocks: 15151
Total count: 869417909
```

Look for `ngx_http_process_request` in the output and confirm that at least one block count is greater than zero. This confirms that the training workload exercised the function. If the entry is missing or all counts are zero, check that `curl` and `hey` succeeded.

## Build the IR-PGO optimized binary

Rebuild by using the merged profile:

```bash
make -C nginx -B -j "$(nproc)" \
    CC="clang -fprofile-use=$HOME/work/prof/ir.profdata"
cp nginx/objs/nginx out/nginx.ir-opt
```

## Collect a context-sensitive profile

Build a second instrumented server. This build uses the IR-PGO profile for regular Clang PGO decisions and adds context-sensitive counters after inlining with `-fcs-profile-generate`:

```bash
make -C nginx -B -j "$(nproc)" \
    CC="clang -fprofile-use=$HOME/work/prof/ir.profdata \
        -fcs-profile-generate=$HOME/work/prof/csir"
cp nginx/objs/nginx out/nginx.csir-instr
```

Start the context-sensitive instrumented server, run the same workload, and stop it:

```bash
out/nginx.csir-instr -p "$HOME/work/run/" -c "$HOME/work/run/nginx.conf" &
nginx_pid=$!
curl -fsS --retry 5 --retry-connrefused --retry-delay 1 "$url"
hey -n "$requests" -c 10 "$url"
kill -QUIT "$nginx_pid"
wait "$nginx_pid"
```

Merge the profiles and display the context-sensitive block counts for `ngx_http_process_request`:

```bash
llvm-profdata merge prof/ir.profdata prof/csir -o prof/csir.profdata
llvm-profdata show --showcs --counts --function=ngx_http_process_request \
    prof/csir.profdata
```

The `--showcs` flag filters for context-sensitive records. Check that at least one block count for `ngx_http_process_request` is greater than zero in this second training run.

## Build the CSIR-PGO optimized binary

Rebuild by using the merged profile. This binary also serves as the input to the BOLT optimization step:

```bash
make -C nginx -B -j "$(nproc)" \
    CC="clang -fprofile-use=$HOME/work/prof/csir.profdata"
cp nginx/objs/nginx out/nginx.csir-opt
```

## What you've accomplished and what's next

You've collected IR-PGO and CSIR-PGO profiles from live training runs and produced two compiler-optimized NGINX binaries.

Next, you'll profile the CSIR-PGO binary with Branch Record Buffer Extension (BRBE) and convert the recording. You'll use LLVM BOLT to optimize the linked binary.
