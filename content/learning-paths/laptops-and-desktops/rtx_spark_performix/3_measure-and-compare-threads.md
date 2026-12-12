---
title: Measure generation and compare thread settings
weight: 4
layout: learningpathall
---

## Compare CPU thread settings

Increasing thread count does not guarantee faster generation. A model request includes different operations, and their parallel work, coordination and memory access can respond differently to thread settings. Begin with measurements rather than assuming that all available cores should be used.

The script sets `intra_op_num_threads` to control parallel execution within operations and keeps `inter_op_num_threads` at one. Read the [ONNX Runtime threading guide](https://onnxruntime.ai/docs/performance/tune-performance/threading.html) for the distinction. This experiment compares configurations; it does not pin specific cores or establish the number of simultaneously active threads at every instant.

## Decide what you want to measure

A user waiting for the first visible output and a user waiting for the rest of an answer experience different parts of the request. The first output can include prompt processing and initial runtime work. Subsequent output reflects the continuing generation loop. Measuring both with one undifferentiated timer can hide the behavior you intended to compare.

Here the comparison focuses on the interval between completed output tokens after the first one. Model loading and the warm-up request sit outside that interval. This does not make those costs unimportant; it makes the question specific enough to answer. For an application that starts a fresh process for every request, you would need a separate startup or end-to-end latency experiment.

## Save the inference worker

Save the complete code as `C:\Workspace\phi-cpu-profile\scripts\timing-worker.py`. It loads the model, warms the session with one generation, then records timestamps for a fresh generation. Token IDs are read after the measured loop, so per-token sequence inspection does not become part of the timing path.

```python
import argparse, json, time, platform
from pathlib import Path
import onnxruntime_genai as oga

p = argparse.ArgumentParser()
p.add_argument('--threads', type=int, default=4)
p.add_argument('--tokens', type=int, default=64)
a = p.parse_args()
root = Path(__file__).resolve().parents[1]
model_dir = root / 'models/phi-4-mini/cpu_and_mobile/cpu-int4-rtn-block-32-acc-level-4'
config = oga.Config(str(model_dir))
config.clear_providers()
config.overlay(json.dumps({
    'model': {
        'decoder': {
            'session_options': {
                'intra_op_num_threads': a.threads,
                'inter_op_num_threads': 1,
            }
        }
    }
}))
started = time.perf_counter()
model = oga.Model(config)
tokenizer = oga.Tokenizer(model)
prompt = '<|system|>You are a helpful assistant.<|end|><|user|>Explain how a CPU executes instructions in a short paragraph.<|end|><|assistant|>'
input_tokens = tokenizer.encode(prompt)
params = oga.GeneratorParams(model)
params.set_search_options(max_length=len(input_tokens) + a.tokens, do_sample=False)

# Warm-up and measured requests share one loaded model; token-ID checks are outside timing.
w = oga.Generator(model, params)
w.append_tokens(input_tokens)
while not w.is_done():
    w.generate_next_token()
del w

results = []
for repeat in range(1):
    g = oga.Generator(model, params)
    t0 = time.perf_counter()
    g.append_tokens(input_tokens)
    times = []
    while not g.is_done():
        g.generate_next_token()
        times.append(time.perf_counter())
    ids = list(map(int, g.get_sequence(0)))[len(input_tokens):]
    results.append({
        'threads': a.threads,
        'repeat': repeat + 1,
        'output_ids': ids,
        'output_count': len(ids),
        'calls': len(times),
        'call_times': times,
        'start': t0,
        'answer': tokenizer.decode(ids),
    })
    del g

print(json.dumps(results[0]), flush=True)
```

Run one request first. Save the complete JSON so you can inspect its token IDs and timestamps without printing them all in the terminal:

```powershell
$singleRunPath = '.\results\single-run-4t.json'
if (Test-Path -LiteralPath $singleRunPath) {
    throw 'Single-run result already exists. Preserve it before another attempt.'
}

$runJson = & '.\tools\python312\python.exe' '.\scripts\timing-worker.py' --threads 4 --tokens 128
$workerExitCode = $LASTEXITCODE
if ($workerExitCode -ne 0) { throw "CPU inference failed with exit code $workerExitCode." }

$runJson | Set-Content -LiteralPath $singleRunPath -Encoding UTF8 -ErrorAction Stop
$run = $runJson | ConvertFrom-Json -ErrorAction Stop

[pscustomobject]@{
    Threads = $run.threads
    OutputTokens = $run.output_count
    Calls = $run.calls
    Answer = $run.answer
    RawResult = (Resolve-Path -LiteralPath $singleRunPath).Path
} | Format-List
```

Selected fields from the tested output were:

```output
Threads      : 4
OutputTokens : 95
Calls        : 96
RawResult    : C:\Workspace\phi-cpu-profile\results\single-run-4t.json
```

The answer explained the fetch-decode-execute cycle. This is a correctness observation for the fixed prompt, not an evaluation of general model quality. In the original nine-request comparison, all measured requests returned identical token IDs; the reader comparison below must be checked independently.

## Understand the timing boundary

The maximum requested output is 128 tokens, but generation can stop earlier. With this prompt, the tested model returned **95 output token IDs**. It took 96 generation calls: the final call completed generation without adding a token. Counting calls as output tokens would therefore be incorrect.

For decode throughput, measure from the completion of the first output token to the completion of the last output token. That spans 94 token intervals for 95 output tokens:

```text
decode tokens/s = (output token count - 1) /
                 (last output completion time - first output completion time)
```

This excludes prefill/first-token latency and the final no-output completion call. The `start` timestamp is taken before `append_tokens`; the first call timestamp minus `start` can be used to inspect a separate first-output latency boundary. The worker emits completion timestamps for this boundary. Model loading and warm-up are outside the measured request; do not combine those setup costs with the decode interval when reporting generation speed.

Notice why the terminal call matters. The runtime can perform a completion check without returning another output ID. If you count that call as a token, or include its time while describing a different token interval, the numerator and denominator no longer describe the same work. Saving IDs and completion timestamps lets you inspect that boundary instead of relying on a visually plausible answer.

## Save the comparison driver

Save this complete code as `C:\Workspace\phi-cpu-profile\scripts\compare-threads.py`. It runs three rounds in rotating order: 4/8/16, 8/16/4, then 16/4/8. Each worker starts a fresh model session and warms it before the measured request. A new results directory preserves each attempt.

The assertions deliberately check the token pattern validated for this pinned example. If they fail, preserve the output and investigate; do not remove them merely to force a result.

```python
import pathlib, subprocess, sys, json, datetime

root = pathlib.Path(__file__).resolve().parents[1]
out = root / 'results' / (
    'corrected-interleaved-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')
)
out.mkdir()
rows = []

for rid, order in enumerate(((4, 8, 16), (8, 16, 4), (16, 4, 8)), 1):
    for t in order:
        p = subprocess.run(
            [sys.executable, str(root / 'scripts/timing-worker.py'), '--threads', str(t), '--tokens', '128'],
            capture_output=True,
            text=True,
        )
        (out / f'r{rid}-t{t}.stderr.txt').write_text(p.stderr)
        if p.returncode:
            raise RuntimeError(p.stderr)

        x = json.loads(p.stdout)
        x['round'] = rid
        n = x['output_count']
        assert n == 95 and x['calls'] == 96
        x['decode_tokens_per_second'] = (n - 1) / (x['call_times'][n - 1] - x['call_times'][0])
        rows.append(x)
        (out / 'results.json').write_text(json.dumps(rows, indent=2))
        print(rid, t, x['decode_tokens_per_second'], flush=True)

print('Evidence:', out, flush=True)
```

Rotating the order reduces the chance that one setting always benefits from running first or always encounters a later background task. The warm-up also gives each newly loaded session a generation before measurement. Neither technique removes every source of variation, which is why the driver preserves individual observations instead of reporting only one average.

Before executing, keep the power mode consistent and avoid starting other CPU-intensive work. Record the active plan; this command does not change it:

```powershell
powercfg.exe /getactivescheme
if ($LASTEXITCODE -ne 0) { throw 'Could not read the active power plan.' }
```

The tested machine reported:

```output
Power Scheme GUID: 381b4222-f694-41f0-9685-ff5bb260df2e  (Balanced)
```

Your plan might differ; record its name with your results rather than treating the table below as a target score.

Run the comparison without Performix collection active. The script preserves every completed row in a new results directory:

```powershell
& '.\tools\python312\python.exe' '.\scripts\compare-threads.py'
$comparisonExitCode = $LASTEXITCODE
$comparisonExitCode
if ($comparisonExitCode -ne 0) {
    throw 'Thread comparison failed. Preserve the partial results.'
}
```

The tested run printed these per-request rates before validation:

```output
1 4 30.549237261878837
1 8 42.25208275809438
1 16 38.13419911493235
2 8 41.60831358889714
2 16 39.156316347150344
2 4 30.318208955131073
3 16 39.53317710418756
3 4 30.361469770374367
3 8 42.35862560845483
Evidence: C:\Workspace\phi-cpu-profile\results\corrected-interleaved-20261210-210728
0
```

The nine printed rates and exit code show that the run completed. Check the saved `results.json` before using these numbers in a comparison table.

## Validate and summarize your measurements

Save the complete code below as `C:\Workspace\phi-cpu-profile\scripts\check-results.py`. This independent, read-only check requires nine rows in the intended rotated order, identical output token IDs, the validated output/call pattern, increasing completion timestamps and rates consistent with the formula. It computes the mean and range instead of relying on the reference table.

```python
import argparse
import json
import math
import statistics
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('results', type=Path)
args = parser.parse_args()
rows = json.loads(args.results.read_text(encoding='utf-8-sig'))
expected = [(r, t) for r, order in enumerate(((4, 8, 16), (8, 16, 4), (16, 4, 8)), 1) for t in order]
if [(x['round'], x['threads']) for x in rows] != expected:
    raise ValueError('Expected nine records in the documented rotated order.')
reference = rows[0]['output_ids']
for row in rows:
    n = row['output_count']
    times = row['call_times']
    if row['output_ids'] != reference or n != len(reference) or n != 95 or row['calls'] != 96:
        raise ValueError('Output IDs or the validated token/call pattern differ.')
    if len(times) != row['calls'] or not all(math.isfinite(x) for x in times):
        raise ValueError('Invalid completion timestamps.')
    if not all(b > a for a, b in zip(times, times[1:])):
        raise ValueError('Completion timestamps are not strictly increasing.')
    calculated = (n - 1) / (times[n - 1] - times[0])
    if not math.isclose(calculated, row['decode_tokens_per_second'], rel_tol=1e-9):
        raise ValueError('Saved rate differs from the documented timing formula.')
print('Nine rotated measurements passed; output token IDs are identical.')
print('Threads  Runs  Mean tokens/s  Minimum  Maximum')
for threads in (4, 8, 16):
    rates = [x['decode_tokens_per_second'] for x in rows if x['threads'] == threads]
    print(f'{threads:7d}  {len(rates):4d}  {statistics.mean(rates):13.2f}  {min(rates):7.2f}  {max(rates):7.2f}')
```

Use the results directory printed by your comparison run. Replace the timestamp below with that directory's actual name, then identify and validate the saved file:

```powershell
$resultsPath = 'C:\Workspace\phi-cpu-profile\results\corrected-interleaved-YYYYMMDD-HHMMSS\results.json'
$resultFile = Get-Item -LiteralPath $resultsPath -ErrorAction Stop

[pscustomobject]@{
    ResultPath = $resultFile.FullName
    Bytes = $resultFile.Length
    SHA256 = (Get-FileHash -LiteralPath $resultFile.FullName -Algorithm SHA256).Hash
} | Format-List

& '.\tools\python312\python.exe' '.\scripts\check-results.py' $resultsPath
$validationExitCode = $LASTEXITCODE
$validationExitCode
if ($validationExitCode -ne 0) {
    throw 'Measurement validation failed. Preserve the results and error.'
}
```

For the tested run, `results.json` was 37,124 bytes with SHA-256 `CD4C9EEAEF4F7BCC3493D156FCBAB59685177E28F1E04E7BDDE73EE075D672AD`. Its validated output was:

```output
Nine rotated measurements passed; output token IDs are identical.
Threads  Runs  Mean tokens/s  Minimum  Maximum
      4     3          30.41    30.32    30.55
      8     3          42.07    41.61    42.36
     16     3          38.94    38.13    39.53
0
```

Your result path, file hash and rates will differ. Keep them together so the summary remains traceable to the nine raw records.

The check never repairs a result or changes its rates. A different output sequence or token pattern needs investigation before using the timing formula. The validated pattern belongs to this fixed model and prompt; changing the workload requires validating the new generation behavior.

## Read the observed results

Use this comparison to make a bounded configuration choice: which tested thread setting generates this fixed response fastest under the recorded conditions? You can answer that question without proving which operation limits scaling. Keep the individual runs so that the decision remains traceable to measurements rather than to a single best-looking number.

The author's Windows run under the Balanced power plan produced these decode rates. Each row summarizes three warmed requests using the same model, prompt and returned token sequence. The table matches the nine printed per-run rates and the validator output above.

| Intra-op threads | Mean tokens/s | Minimum–maximum tokens/s |
| --- | ---: | ---: |
| 4 | 30.41 | 30.32–30.55 |
| 8 | 42.07 | 41.61–42.36 |
| 16 | 38.94 | 38.13–39.53 |

Eight threads was fastest among these tested settings. These are short requests, not a sustained-load benchmark. Power plan was recorded but CPU frequency and core placement were not fixed, and background applications were not forcibly stopped. Another prompt, context length, machine or runtime can produce a different result. The timing results establish an observed difference; they do not explain its cause.

Read the spread as well as the mean. If two settings are very close compared with their run-to-run variation, an extra decimal place does not make their ranking more convincing. In this example, the useful observation is the pattern across the selected settings. The next investigation should start from that pattern, rather than assume a particular bottleneck caused it.

Keep your measurement files even when your numbers differ from the table. They let you check whether the output sequence stayed the same, whether every requested run completed, and whether the rate was calculated over the intended interval. A different result with fully recorded conditions is more useful than a matching number obtained with an unclear method.

## What you have learned

You have separated actual output tokens from generation calls and compared thread settings with a consistent decode metric. Next, use a separate profiling session to observe which runtime functions appear while the workload runs.
