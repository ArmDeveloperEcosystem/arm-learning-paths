---
title: (Optional) Optimize PostgreSQL with PGO and BOLT 
description: Use the same ThinLTO, IR-PGO, CSIR-PGO, and BOLT stages with a source-built PostgreSQL server, using pgbench as the training and benchmark workload.
weight: 8

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## What changes when you switch from NGINX to PostgreSQL

Apply the same four-stage ThinLTO, intermediate representation profile-guided optimization (IR-PGO), context-sensitive IR-PGO (CSIR-PGO), and LLVM BOLT workflow to a source-built PostgreSQL server. Use `pgbench` to train and benchmark each build.

The optimization stages are the same as the NGINX workflow. Three build mechanics differ:

- PostgreSQL uses `configure` and `make install`. It places the server binary at `$HOME/pg-work/out/bin/postgres`. Profile flags go through the `COPT` make variable, not `CC`.
- The server forks a new backend for each client connection. The profiling runtime writes one file per process, so `LLVM_PROFILE_FILE` needs to include a `%p` pattern. For instrumented builds, `enable_coverage=yes` lets the runtime pass the libpq exit check.
- `pgbench` is the training and benchmark workload. Run `pgbench -i -q` to reinitialize the benchmark tables before each training or benchmark run.

For more information about `pgbench` and baseline PostgreSQL tuning on Arm, see [Benchmark PostgreSQL with pgbench](/learning-paths/servers-and-cloud-computing/postgresql-cobalt/benchmark-and-tuning/).

## Download and build PostgreSQL with ThinLTO

Create a working directory and download the PostgreSQL 17.11 source:

```bash
cd $HOME && mkdir -p pg-work && cd pg-work
curl -fLO https://ftp.postgresql.org/pub/source/v17.11/postgresql-17.11.tar.bz2
mkdir -p postgresql build prof/{ir,csir} socket
tar -xjf postgresql-17.11.tar.bz2 -C postgresql --strip-components=1
```

Install the PostgreSQL build dependencies:

```bash
sudo apt-get install bison flex perl pkg-config -y
```

Set the compiler environment variables and configure:

```bash
export CC=clang AR=llvm-ar RANLIB=llvm-ranlib
export CFLAGS="-O2 -g -flto=thin"
export LDFLAGS="-flto=thin -fuse-ld=lld -Wl,--emit-relocs -Wl,--build-id"

cd build
../postgresql/configure --prefix="$HOME/pg-work/out" \
    --without-icu --without-readline --without-zlib
make -j "$(nproc)"
make install
cd "$HOME/pg-work"
```

## Set up a local database cluster

Create a cluster that listens on a private Unix socket. You reuse the same cluster for every training and benchmark run, and `pgbench -i` reinitializes the benchmark tables before each run:

```bash
export PATH="$HOME/pg-work/out/bin:$PATH"
export PGDATA="$HOME/pg-work/data" PGHOST="$HOME/pg-work/socket" PGPORT=55432
export PGDATABASE=postgres PGUSER="$(id -un)" LC_ALL=C

initdb -D "$PGDATA" -A trust --locale=C
cat >> "$PGDATA/postgresql.conf" <<EOF
listen_addresses = ''
unix_socket_directories = '$PGHOST'
port = $PGPORT
EOF
```

## Collect and use an IR-PGO profile

Rebuild the server with `-fprofile-generate`. Include `enable_coverage=yes` for instrumented builds:

```bash
make -C build clean
make -C build -j "$(nproc)" COPT="-fprofile-generate" enable_coverage=yes
cp build/src/backend/postgres out/bin/postgres.ir-instr
```

Run the `pgbench` workload:

```bash
LLVM_PROFILE_FILE="$HOME/pg-work/prof/ir/%p-%2m.profraw" \
    pg_ctl -p "$HOME/pg-work/out/bin/postgres.ir-instr" -l postgres.log -w start
pgbench -i -q
pgbench -P 10 -T 120
pg_ctl -m smart -w stop
```

The `-T 120` option runs each `pgbench` workload for two minutes. The `-P 10` option shows elapsed time and throughput every 10 seconds. The shell runs `pg_ctl` to stop the server only after `pgbench` finishes.

Merge the raw profiles and display the block counts for `PostgresMain`:

```bash
llvm-profdata merge prof/ir -o prof/ir.profdata
llvm-profdata show --counts --function=PostgresMain prof/ir.profdata
```

Check that at least one block count for `PostgresMain` is greater than zero.

Rebuild with the IR profile:

```bash
make -C build clean
make -C build -j "$(nproc)" \
    COPT="-fprofile-use=$HOME/pg-work/prof/ir.profdata"
cp build/src/backend/postgres out/bin/postgres.ir-opt
```

## Add a context-sensitive profile

Build the CSIR-PGO instrumented server:

```bash
make -C build clean
make -C build -j "$(nproc)" \
    COPT="-fprofile-use=$HOME/pg-work/prof/ir.profdata -fcs-profile-generate" \
    enable_coverage=yes
cp build/src/backend/postgres out/bin/postgres.csir-instr
```

Run the same workload and stop the server:

```bash
LLVM_PROFILE_FILE="$HOME/pg-work/prof/csir/%p-%2m.profraw" \
    pg_ctl -p "$HOME/pg-work/out/bin/postgres.csir-instr" -l postgres.log -w start
pgbench -i -q
pgbench -P 10 -T 120
pg_ctl -m smart -w stop
```

Merge the profiles from both instrumentation passes and view the context-sensitive block counts for `PostgresMain`:

```bash
llvm-profdata merge prof/ir.profdata prof/csir -o prof/csir.profdata
llvm-profdata show --showcs --counts --function=PostgresMain prof/csir.profdata
```

Check that at least one block count for `PostgresMain` is greater than zero in this second training run.

Build the CSIR-PGO optimized server for use with BOLT:

```bash
make -C build clean
make -C build -j "$(nproc)" \
    COPT="-fprofile-use=$HOME/pg-work/prof/csir.profdata"
cp build/src/backend/postgres out/bin/postgres.csir-opt
```

## Optimize with BOLT and BRBE

Start the CSIR-PGO server under `perf record`:

```bash
perf record -e cycles:u -j any,u -o prof/brbe.data -- \
    out/bin/postgres.csir-opt > brbe.log 2>&1 &
recorder=$!
```
The command runs in the background and writes its output to `brbe.log`. Continue with the next command when the shell prompt returns.

Because `perf` starts PostgreSQL directly, use `pg_isready` to wait for the server to accept connections before running `pgbench`:

```bash
until pg_isready -q; do sleep 1; done
pgbench -i -q
pgbench -P 10 -T 120
```

Stop the server and wait for `perf` to finish writing the recording:

```bash
pg_ctl -m smart -w stop
wait "$recorder"
```

View the first branch entry from the PostgreSQL recording. Check for two addresses that are separated by a slash:

```bash
perf script -i prof/brbe.data -F brstack | awk 'NF {print $1; exit}'
```

Convert the recording and optimize:

```bash
perf2bolt -p prof/brbe.data -o prof/brbe.fdata out/bin/postgres.csir-opt
llvm-bolt out/bin/postgres.csir-opt -o out/bin/postgres.csir-opt.bolt \
    --data prof/brbe.fdata \
    --skip-funcs='ExecInterpExpr.*/1' \
    -reorder-blocks=ext-tsp -reorder-functions=hfsort \
    -split-functions -split-all-cold -split-eh --dyno-stats
```

`--skip-funcs='ExecInterpExpr.*/1'` excludes the expression interpreter from BOLT reordering. That function uses computed gotos that BOLT can't safely restructure.

Confirm the version of the optimized binary:

```bash
out/bin/postgres.csir-opt.bolt --version
```

The expected output is:

```output
postgres (PostgreSQL) 17.11
```

## Compare the builds

Run `pgbench` three times per build. The loop reinitializes the tables before each run and saves each report to `out/compare.<binary>.<run>.txt`:

```bash
for binary in postgres postgres.ir-opt postgres.csir-opt postgres.csir-opt.bolt; do
    printf '\n%s\n' "$binary"
    pg_ctl -p "$HOME/pg-work/out/bin/$binary" -l postgres.log -w start || break
    for run in 1 2 3; do
        pgbench -i -q && pgbench -P 10 -T 120 | tee "out/compare.$binary.$run.txt"
    done
    pg_ctl -m smart -w stop || break
done
```

For each build, print the median transactions per second (`tps`) across the three runs, excluding the initial connection time:

```bash
for binary in postgres postgres.ir-opt postgres.csir-opt postgres.csir-opt.bolt; do
    awk '/^tps = .*without initial connection time/ {print $3}' out/compare."$binary".{1,2,3}.txt |
        LC_ALL=C sort -n |
        awk -v binary="$binary" 'NR == 2 {median = $1}
            END {print binary, (NR == 3 ? median : "Check the three reports")}'
done
```

Compare your results with NGINX to see how the two workloads respond to the same optimizations. Identify the optimization stage that gives you the largest improvement.

## What you've accomplished

You've applied the full workflow — ThinLTO, IR-PGO, CSIR-PGO, and BOLT — to PostgreSQL, using `pgbench` to train and benchmark each build.

