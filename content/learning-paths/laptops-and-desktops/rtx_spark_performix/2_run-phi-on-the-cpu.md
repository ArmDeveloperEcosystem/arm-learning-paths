---
title: Prepare the Phi CPU model
weight: 3
layout: learningpathall
---

## Prepare one fixed Phi model

A useful measurement starts with a known input. The model in this example is Microsoft's CPU INT4 ONNX conversion of Phi-4-mini. It is different from a GGUF model and must be used with the runtime configuration and tokenizer files distributed with it.

The pinned model revision is `fc04c8f93df696602fd9f300a30d1bf2e3081347`. Keep the repository's `LICENSE` and `README.md` with the downloaded assets. The download selects only the CPU model directory, avoiding an unrelated GPU variant.

## Understand the model assets

The files have different roles. `model.onnx` describes the computation graph, while `model.onnx.data` contains external model data. The tokenizer files translate text into the integer IDs used by the model and translate generated IDs back into text. `genai_config.json` tells the generation runtime how to use this particular model package. Keeping the complete CPU directory avoids assembling a combination of files that was never intended to work together.

INT4 identifies the selected quantized model variant. For this lesson, treat that choice as fixed: you are studying thread settings within one workload. Changing precision at the same time would also change the work performed, making a speed difference harder to interpret. No accuracy or precision comparison is part of this exercise.

## Save the download script

In a text editor, save the complete code below as `C:\Workspace\phi-cpu-profile\scripts\download-model.py`. If you chose another root, save it under that root's `scripts` directory. Save as UTF-8, with the `.py` extension rather than `.py.txt`; do not copy the Markdown fences.

```python
from pathlib import Path
from huggingface_hub import snapshot_download

root = Path(__file__).resolve().parents[1]
snapshot_download(
    repo_id="microsoft/Phi-4-mini-instruct-onnx",
    revision="fc04c8f93df696602fd9f300a30d1bf2e3081347",
    allow_patterns=["cpu_and_mobile/cpu-int4-rtn-block-32-acc-level-4/*",
                    "LICENSE", "README.md"],
    local_dir=root / "models/phi-4-mini",
    max_workers=3,
)
print("Model download completed.")
```

Run it from Windows PowerShell in the workspace root and check the download exit code:

```powershell
& '.\tools\python312\python.exe' '.\scripts\download-model.py'
$downloadExitCode = $LASTEXITCODE
$downloadExitCode
if ($downloadExitCode -ne 0) { throw 'Model download failed.' }
```

The tested run fetched 13 files, printed `Model download completed.`, and exited with code `0`. Progress updates and the final message can appear on the same terminal line. Download completion does not yet prove that all required model assets are present.

Check the downloaded CPU model files and the repository's license and README separately:

```powershell
$modelDir = '.\models\phi-4-mini\cpu_and_mobile\cpu-int4-rtn-block-32-acc-level-4'
Get-ChildItem -LiteralPath $modelDir -File -ErrorAction Stop |
    Sort-Object Name |
    Select-Object Name,Length

Get-Item -LiteralPath '.\models\phi-4-mini\LICENSE','.\models\phi-4-mini\README.md' -ErrorAction Stop |
    Select-Object Name,Length
```

On the tested NVIDIA RTX Spark, the CPU directory contained:

```output
Name                        Length
----                        ------
added_tokens.json              249
config.json                   2504
configuration_phi3.py        10875
genai_config.json             1520
merges.txt                 2418348
model.onnx                52118230
model.onnx.data         4856573952
special_tokens_map.json        587
tokenizer.json            15524095
tokenizer_config.json         2960
vocab.json                 3910310
```

The repository root also contained:

```output
Name      Length
----      ------
LICENSE     1084
README.md   4659
```

These 11 CPU files and two top-level files account for the 13 files fetched in the tested run. File sizes can change with a different model revision.

Inspect the model's generation configuration:

```powershell
Get-Content -LiteralPath (Join-Path $modelDir 'genai_config.json') -Raw -ErrorAction Stop
```

The tested file sets `filename` to `model.onnx`, leaves `provider_options` empty, sets `do_sample` to `false`, and reports `context_length` as `131072`. These are configuration values; they do not establish which provider runs inference or how much context memory a later request will allocate.

The model graph, external weight data, configuration and tokenizer files work together. Preserve their relative paths. A successful file listing checks their presence, not their contents or inference correctness.

After the file check, you have established that the expected package is present. You have not yet established that the runtime can execute it. That distinction helps with troubleshooting: a missing weight file belongs to preparation, while an error during model loading or generation belongs to the next stage. Keep the original error output rather than immediately changing several packages at once.

## Record and check model integrity

Save the complete code below as `C:\Workspace\phi-cpu-profile\scripts\model-integrity.py`. It records filenames and SHA256 values without overwriting an existing baseline. Check mode only reads files and compares them with the saved baseline. Keep the baseline outside the model directory so it does not become part of its own input.

This checks later local changes; it is not an independent comparison with publisher-provided checksums. If you intentionally select a different model revision, use a new baseline rather than overwriting the original experiment's reference.

```python
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('mode', choices=['record', 'check'])
parser.add_argument('--model-dir', type=Path, required=True)
parser.add_argument('--baseline', type=Path, required=True)
args = parser.parse_args()
model_dir = args.model_dir.resolve(strict=True)
baseline = args.baseline.resolve()
if not model_dir.is_dir() or baseline == model_dir or model_dir in baseline.parents:
    raise ValueError('Use a model directory and a baseline outside that directory.')

def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()

files = sorted(p for p in model_dir.iterdir() if p.is_file())
if not files:
    raise ValueError('The model directory contains no files.')
current = {p.name: digest(p) for p in files}
if args.mode == 'record':
    baseline.parent.mkdir(parents=True, exist_ok=True)
    with baseline.open('x', encoding='utf-8') as stream:
        json.dump(current, stream, indent=2)
    print(f'Recorded local SHA256 baseline: {baseline}')
else:
    expected = json.loads(baseline.read_text(encoding='utf-8'))
    if current != expected:
        raise ValueError('Model files differ from the baseline; preserve both for investigation.')
    print(f'All {len(current)} model files match the local baseline.')
```

Record the baseline once, from Windows PowerShell in the workspace root. Preserve an existing baseline instead of overwriting it:

```powershell
$baselinePath = '.\results\model-hashes.json'
if (Test-Path -LiteralPath $baselinePath) {
    throw 'The baseline already exists. Preserve it before starting another attempt.'
}

& '.\tools\python312\python.exe' '.\scripts\model-integrity.py' record `
    --model-dir '.\models\phi-4-mini\cpu_and_mobile\cpu-int4-rtn-block-32-acc-level-4' `
    --baseline $baselinePath
$integrityExitCode = $LASTEXITCODE
$integrityExitCode
if ($integrityExitCode -ne 0) { throw 'Baseline creation failed.' }

Get-Item -LiteralPath $baselinePath -ErrorAction Stop |
    Select-Object Name,Length
```

The tested run reported `Recorded local SHA256 baseline: C:\Workspace\phi-cpu-profile\results\model-hashes.json`, returned exit code `0`, and created `model-hashes.json` with a length of 997 bytes. This script hashes the 11 files directly inside the CPU model directory; the top-level `LICENSE` and `README.md` are not included in this local baseline. The tested JSON baseline contained 11 filenames matching the CPU directory listing.

After the measurements, run check mode with the same paths. It can also run from a new session after changing to the workspace root:

```powershell
& '.\tools\python312\python.exe' '.\scripts\model-integrity.py' check `
    --model-dir '.\models\phi-4-mini\cpu_and_mobile\cpu-int4-rtn-block-32-acc-level-4' `
    --baseline '.\results\model-hashes.json'
$integrityExitCode = $LASTEXITCODE
$integrityExitCode
if ($integrityExitCode -ne 0) {
    throw 'Model integrity check failed. Preserve the files and baseline.'
}
```

The tested check returned:

```output
All 11 model files match the local baseline.
0
```

This confirms that the 11 CPU model files matched the local baseline after measurement. It is not a comparison with publisher-provided hashes.

On the next page you will save the full inference script, execute one request and inspect the generated text before measuring different thread settings. Keeping download verification separate from inference makes a failure easier to locate.

## What you have learned

You have obtained a fixed CPU model revision and recorded a local integrity baseline. The next step turns that fixed input into a measured request with explicit token and timing boundaries.
