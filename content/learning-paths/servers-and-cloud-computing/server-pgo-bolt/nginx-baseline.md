---
title: Build a ThinLTO baseline and define a repeatable workload
description: Configure NGINX with ThinLTO and relocations, build the baseline binary, and define the HTTP workload used to train and benchmark each optimization stage.
weight: 4

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Configure NGINX for ThinLTO

After setting up tools to build and profile NGINX, build a ThinLTO baseline. 

Start by running `configure` from the NGINX source directory. Use Clang and LLD with ThinLTO enabled:

```bash
cd "$HOME/work/nginx"
./configure \
    --prefix="$HOME/work/run" \
    --with-cc=clang \
    --with-cc-opt="-O2 -g -flto=thin" \
    --with-ld-opt="-flto=thin -fuse-ld=lld -Wl,--emit-relocs -Wl,--build-id"
cd "$HOME/work"
```
The `--emit-relocs` linker flag preserves relocations so that BOLT can rewrite the binary later. The `--build-id` flag embeds a build identifier that BOLT uses to match profile data to the binary.

The `configure` step runs once. It writes the NGINX `Makefile` with the base compiler and linker flags baked in. Later builds override the `CC` variable to inject profile flags without reconfiguring.

The final `cd "$HOME/work"` returns you to the working directory. You'll run the rest of this Learning Path from `$HOME/work` and use paths relative to it, such as `nginx`, `out`, `prof`, and `run`. If you open a new terminal, run `cd "$HOME/work"` first.

## Build the ThinLTO baseline

Build NGINX with the configured flags and copy the binary to the `out` directory:

```bash
make -C nginx -j "$(nproc)"
cp nginx/objs/nginx out/nginx.thinlto
```
The `-C nginx` option tells `make` to run in the `nginx` source directory, so you don't need to change directories. 

This binary is the baseline for the final comparison. All subsequent builds start from the same configured source tree.

## Set up the HTTP workload

The workload variables and server configuration are reused for every training and benchmark run. Set them once in your current shell:

```bash
port=18080
url="http://127.0.0.1:$port/"
requests=1000000
```

Use this shell for the rest of the Learning Path. If you're forced to start a new shell, run `cd "$HOME/work"` and set the variables again.

Write the NGINX configuration. The server uses one worker process, listens on the loopback interface, and returns a fixed plain-text response:

```bash
cat > run/nginx.conf <<EOF
daemon off;
worker_processes 1;
pid logs/nginx.pid;
error_log stderr warn;

events {
    worker_connections 1024;
}

http {
    access_log logs/access.log;

    server {
        listen 127.0.0.1:$port;

        location / {
            default_type text/plain;
            return 200 "Hello, World!\n";
        }
    }
}
EOF
```

A fixed response removes I/O variability from the measurement. One worker process maps all profiling data to a single binary, which simplifies both the compiler and BOLT profile collection.

## Record baseline throughput

Start the ThinLTO binary in the background and verify that it returns the expected response:

```bash
out/nginx.thinlto -p "$HOME/work/run/" -c "$HOME/work/run/nginx.conf" &
nginx_pid=$!
curl -fsS --retry 5 --retry-connrefused --retry-delay 1 "$url"
```

Run the load test with `hey`. The `tee` command saves the full report to `out/hey.thinlto.txt` so that you can refer to the baseline later:

```bash
hey -n "$requests" -c 10 "$url" | tee out/hey.thinlto.txt
```

The `hey` option `-c 10` opens 10 concurrent connections. `hey` reuses them with HTTP keep-alive by default. This keeps the benchmark focused on NGINX request processing instead of TCP connection setup.

Stop the server. The `kill -QUIT` command stops NGINX gracefully, and `wait` returns after it exits:

```bash
kill -QUIT "$nginx_pid"
wait "$nginx_pid"
```

The summary includes a `Requests/sec` line. To print the baseline value again at any point, run:

```bash
grep "Requests/sec" out/hey.thinlto.txt
```

The output is similar to:

```output
  Requests/sec:	219057.8058
```

This is your baseline throughput. In the final comparison, you'll measure the ThinLTO, intermediate representation profile-guided optimization (IR-PGO), context-sensitive IR-PGO (CSIR-PGO), and BOLT builds against it. All builds use the same `$requests` and `-c 10` options, so the numbers are directly comparable. Your baseline value depends on your system.

The expected status code distribution in the saved report is:

```output
Status code distribution:
  [200]  1000000 responses
```

If you see non-200 responses, check `run/logs/access.log` and the NGINX error output in your terminal. Then, confirm that port `18080` isn't already in use.

## What you've accomplished and what's next

You've built the ThinLTO baseline binary and confirmed that the workload produces error-free responses. You've saved the baseline `hey` report to `out/hey.thinlto.txt`.

Next, you'll build two compiler-instrumented binaries and collect profiles from each training run. You'll use the profiles to produce IR-PGO and CSIR-PGO optimized binaries.


