---
title: Collect a CPU profile with Arm Performix
weight: 5
layout: learningpathall
---

## Collect a Code Hotspots profile

The speed comparison tells you how the configurations performed. A profile gives a different view: it records samples associated with executing code, then organizes them into functions and call paths. In this example, collection is for qualitative observation, not a precise explanation of the throughput difference.

Profiling changes the question from “How long did generation take?” to “Which executing code did the collector observe?” The persistent workload repeats requests so that there is activity while the collector attaches. Its capture can contain both prompt and generation work, so it should not be treated as the exact decode-only timing window from the speed experiment.

This page uses four threads as the illustrative baseline because a fixed reference setting makes the collection steps easier to follow. It does not reverse the earlier observation that eight threads was faster for the measured prompt. You can learn how to read one profile before designing a controlled comparison between two profiles.

## Prepare symbols and the target

Symbols associate machine-code addresses with function names. A PDB (Program Database) must belong to the binary being inspected; matching the filename alone is insufficient. This procedure reads symbol identities with Windows DbgHelp, extracts the official Python symbol packages without an installer, and obtains the ORT PDB using its GUID/Age key on Microsoft's symbol server. It writes new matching PDBs beside the workspace binaries; it never patches a binary, changes a PDB header or overwrites an existing mismatched symbol file.

Save this complete code as `C:\Workspace\phi-cpu-profile\scripts\prepare-symbols.py`. It targets the exact Python version prepared on page one. The ORT PDB is approximately 480 MB; allow additional disk space for its download cache and installed copy.

```python
import argparse
import ctypes as c
import ctypes.wintypes as w
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import uuid
from pathlib import Path
import olefile

class GUID(c.Structure):
    _fields_ = [('Data1', w.DWORD), ('Data2', w.WORD),
                ('Data3', w.WORD), ('Data4', c.c_ubyte * 8)]

class IndexInfo(c.Structure):
    _fields_ = [('sizeofstruct', w.DWORD), ('file', w.WCHAR * 261),
                ('stripped', w.BOOL), ('timestamp', w.DWORD), ('size', w.DWORD),
                ('dbgfile', w.WCHAR * 261), ('pdbfile', w.WCHAR * 261),
                ('guid', GUID), ('sig', w.DWORD), ('age', w.DWORD)]

get_index = c.WinDLL('dbghelp.dll', use_last_error=True).SymSrvGetFileIndexInfoW
get_index.argtypes = [w.LPCWSTR, c.POINTER(IndexInfo), w.DWORD]
get_index.restype = w.BOOL

def identity(path):
    info = IndexInfo()
    info.sizeofstruct = c.sizeof(info)
    if not get_index(str(path), c.byref(info), 0):
        raise OSError(c.get_last_error(), f'Cannot read symbol identity: {path}')
    return uuid.UUID(bytes_le=bytes(info.guid)), info.age

def matching(binary, pdb):
    return identity(binary) == identity(pdb)

parser = argparse.ArgumentParser()
parser.add_argument('--cache-dir', type=Path, required=True)
args = parser.parse_args()
cache = args.cache_dir.resolve()
cache.mkdir(parents=True, exist_ok=True)
if sys.version_info[:3] != (3, 12, 10):
    raise RuntimeError('This symbol procedure targets Python 3.12.10 only.')
python_dir = Path(sys.executable).resolve().parent
binary = python_dir / 'python.exe'
data = binary.read_bytes()
pe_offset = int.from_bytes(data[60:64], 'little')
if int.from_bytes(data[pe_offset + 4:pe_offset + 6], 'little') != 0xAA64:
    raise RuntimeError('An ARM64 Python executable is required.')

def obtain(url, target):
    if not target.exists():
        partial = target.with_name(target.name + '.partial')
        with urllib.request.urlopen(url, timeout=60) as response, partial.open('wb') as output:
            shutil.copyfileobj(response, output)
        partial.replace(target)
    return target

report = []
with tempfile.TemporaryDirectory(dir=cache) as temporary:
    work = Path(temporary)
    for package in ('exe_pdb', 'core_pdb'):
        source = obtain(f'https://www.python.org/ftp/python/3.12.10/arm64/{package}.msi',
                        cache / f'{package}.msi')
        destination = work / package
        destination.mkdir()
        cabinets = []
        with olefile.OleFileIO(str(source)) as archive:
            for number, stream in enumerate(archive.listdir()):
                payload = archive.openstream(stream).read()
                if payload.startswith(b'MSCF'):
                    cab = work / f'{package}-{number}.cab'
                    cab.write_bytes(payload)
                    cabinets.append(cab)
        if not cabinets:
            raise RuntimeError(f'No embedded cabinet found in {source}')
        for cab in cabinets:
            subprocess.run(['expand.exe', '-F:*', str(cab), str(destination)], check=True)
        for executable, name in ((python_dir / 'python.exe', 'python.pdb'),
                                 (python_dir / 'python312.dll', 'python312.pdb')):
            target = python_dir / name
            if target.exists():
                if not matching(executable, target):
                    raise RuntimeError(f'Existing PDB does not match; left unchanged: {target}')
                continue
            for candidate in destination.iterdir():
                if candidate.is_file() and candidate.read_bytes().startswith(b'Microsoft C/C++ MSF'):
                    if candidate.suffix.lower() != '.pdb':
                        renamed = candidate.with_suffix('.pdb')
                        candidate.rename(renamed)
                        candidate = renamed
                    if matching(executable, candidate):
                        with target.open('xb') as output, candidate.open('rb') as source_stream:
                            shutil.copyfileobj(source_stream, output)
                        break
    for binary_name, pdb_name in (('python.exe', 'python.pdb'), ('python312.dll', 'python312.pdb')):
        if not matching(python_dir / binary_name, python_dir / pdb_name):
            raise RuntimeError(f'Python symbol check failed: {pdb_name}')
        report.append({'binary': binary_name, 'pdb': pdb_name, 'matched': True})

spec = importlib.util.find_spec('onnxruntime')
ort_dir = Path(next(iter(spec.submodule_search_locations))) / 'capi'
ort_binary = ort_dir / 'onnxruntime.dll'
guid, age = identity(ort_binary)
key = guid.hex.upper() + f'{age:X}'
candidate = obtain(f'https://msdl.microsoft.com/download/symbols/onnxruntime.pdb/{key}/onnxruntime.pdb',
                   cache / f'onnxruntime-{key}.pdb')
if not matching(ort_binary, candidate):
    raise RuntimeError('Downloaded ORT PDB identity differs from its binary.')
target = ort_dir / 'onnxruntime.pdb'
if target.exists():
    if not matching(ort_binary, target):
        raise RuntimeError('Existing ORT PDB does not match; left unchanged.')
else:
    with target.open('xb') as output, candidate.open('rb') as source_stream:
        shutil.copyfileobj(source_stream, output)
report.append({'binary': str(ort_binary), 'pdb': str(target), 'matched': True})
print(json.dumps(report, indent=2))
```

Run the preparation with the workspace interpreter. This is essential: the script prepares symbols for the Python executable that runs it.

```powershell
& '.\tools\python312\python.exe' '.\scripts\prepare-symbols.py' `
    --cache-dir '.\tools\symbol-downloads'
$symbolExitCode = $LASTEXITCODE
$symbolExitCode
if ($symbolExitCode -ne 0) { throw 'Symbol preparation failed. Preserve the reported files and error.' }
```

The tested run expanded the official Python symbol packages and reported matching PDBs for all three binaries. The final report and exit code were:

```output
[
  {
    "binary": "python.exe",
    "pdb": "python.pdb",
    "matched": true
  },
  {
    "binary": "python312.dll",
    "pdb": "python312.pdb",
    "matched": true
  },
  {
    "binary": "C:\\Workspace\\phi-cpu-profile\\tools\\python312\\Lib\\site-packages\\onnxruntime\\capi\\onnxruntime.dll",
    "pdb": "C:\\Workspace\\phi-cpu-profile\\tools\\python312\\Lib\\site-packages\\onnxruntime\\capi\\onnxruntime.pdb",
    "matched": true
  }
]
0
```

Each final report entry must say `matched: true`. Cached downloads are accepted only when the extracted/selected PDB identity matches the target binary. On a mismatch the script stops and leaves an existing installed PDB unchanged. Source files are not automatically supplied with PDBs, and public-only assembly symbols can still remain unnamed in a collector.

In Performix, select the SSH target for this Windows machine. For a same-machine target, the tested host was `127.0.0.1`, port `22`. Use your own Windows username and authenticate inside Performix. Windows Hello PIN and account password are different credentials. Select **Test Connection** and confirm **Connection successful!** before preparing the workload. Use the GUI for Recipe execution.

The connection test confirms target access in this session. Collection permissions and a successful Code Hotspots Run still need to be checked separately.

The desktop interface, SSH target connection and inference process each have a separate role. SSH lets Performix manage collection on the target, even when that target is the same physical computer. The Python process performs inference. A successful connection test therefore does not prove that the requested workload PID still exists, just as a running workload does not prove that target authentication is complete.

## Save the persistent workload

A short script can finish before you attach the profiler. This workload instead keeps one model loaded and repeats the same request for up to ten minutes. Its purpose is to provide activity while you configure and collect a short profile. It is not the throughput benchmark from the previous page.

Save the following complete code as `C:\Workspace\phi-cpu-profile\scripts\profile-phi.py`:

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

import os
print(json.dumps({'pid': os.getpid(), 'threads': a.threads, 'status': 'model_loaded'}), flush=True)
deadline = time.monotonic() + 600
iteration = 0
while time.monotonic() < deadline:
    generator = oga.Generator(model, params)
    generator.append_tokens(input_tokens)
    while not generator.is_done():
        generator.generate_next_token()
    iteration += 1
    print(json.dumps({
        'iteration': iteration,
        'generated_tokens': len(generator.get_sequence(0)) - len(input_tokens),
    }), flush=True)
    del generator
print('Workload finished.', flush=True)
```

In a separate Windows PowerShell window, go to the workspace and run:

```powershell
Set-Location 'C:\Workspace\phi-cpu-profile'
& '.\tools\python312\python.exe' '.\scripts\profile-phi.py' --threads 4 --tokens 256
```

Read the printed `pid` after `model_loaded`. Wait for at least one completed `iteration` so the workload has already performed inference. Keep this terminal open. The printed generated-token count is the returned sequence-length difference, not the number of generator calls.

A completed iteration is a practical readiness signal: the model has loaded and at least one request has finished. Attaching before model loading completes could collect setup activity when you intended to observe repeated inference. Letting the workload finish before attachment creates the opposite problem—the collector has no live process to inspect.

## Attach to the current process

In **Recipes → Code Hotspots**, set the following values. The saved successful Run metadata confirms an attached process, Normal sampling and a ten-second limit; the table describes the intended settings rather than quoting every GUI field label.

| Setting | Value |
| --- | --- |
| Target | Your connected Windows target |
| Process selection | Attach to the running workload |
| PID | The PID printed by this invocation |
| Collection limit | 10 seconds |
| Sampling frequency | Normal |

Check the frequency before starting. Do not copy a PID from an example or a previous run; each process has its own lifetime.

Start one collection. The configured ten-second limit is not total wall-clock time: setup, interruption, symbol processing and transfer can take longer. The successful example completed in 37 seconds overall.

Normal is the chosen collection condition for the selected example, so record it with the duration and thread setting. A higher frequency changes the sampling configuration and can change collection overhead. A longer duration changes the observation window. Changing either should create a separate result rather than silently replacing the baseline under the same label.

## Verify the Run

Wait for the result page and confirm the run succeeded. In **Run Details**, check the process, **Normal** frequency and configured ten-second duration. Name it `Phi4Mini-CPU-4T-Normal-10s-Baseline` to keep it distinct from other conditions.

![Performix Run Details showing a ten-second profiling limit and a total run duration of 37 seconds for the saved Phi baseline.#center](images/phi4mini-cpu-4t-normal-10s-run-details.png)

In this example, **Profiling time limit** is 10 seconds, while **Total run duration** is 37 seconds. The latter includes work outside the configured profiling limit, such as setup and result handling; it is not a measurement of model generation speed. The saved Run metadata records `run.result` as `success`, `run.workload.type` as `Attach`, `run.workload.pid` as `17340`, `run.timeout` as `10`, and `sampling_freq` as `normal`. The PID will differ when you start your own workload. The parameter line is clipped in the screenshot, so use Run metadata or Logs to check the full setting.

The successful Run contains **1,779 periodic samples**. This is one short capture, so treat small percentage differences and rankings as observations to investigate rather than precise performance comparisons.

## What you have learned

You have collected a bounded profile of a live inference process and verified the settings that produced it. The next page uses the saved views to distinguish a function's own samples from samples in its descendants.
