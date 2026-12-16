---
title: "Compile the NSS checkpoint into an ExecuTorch program"
weight: 3
layout: learningpathall
---

## Fetch the checkpoint and captured frames

Review the terms for [Arm Neural Super Sampling](https://huggingface.co/Arm/neural-super-sampling), [Neural Graphics Model Gym](https://github.com/arm/neural-graphics-model-gym) and the [Arm Neural Graphics Dataset](https://huggingface.co/datasets/Arm/neural-graphics-dataset). The capture download is approximately 2.8 GB.

```bash
.aot/bin/python tools/prepare_nss_assets.py
.aot/bin/python tools/fetch_nss_dataset.py
.aot/bin/python tools/prepare_nss_accuracy_sequence.py --frames 3
```

The scripts verify the pinned model and Model Gym sources, check the dataset digest and extract three consecutive frames. The capture contains color, depth and motion. The sequence records jitter, exposure and history resets. Android performs the pixel conversion and reconstruction. Ground truth never enters inference.

## Lower the INT8 graph

Use a fresh output directory. The exporter preserves the quantization-aware training parameters and encodes 14 convolution biases as INT32 using the input and per-channel weight scales. It checks those constants against the published graph before compiling a fresh graph through TOSA 1.0 INT and Arm Model Converter.

```bash
.aot/bin/python tools/export_fresh.py --output artifacts/export --external-input --external-output
```

The two external flags leave graph input and output storage outside the ExecuTorch memory plan. The runtime will supply the allocations when it loads the Method. Inspect the exported program.

```bash
.aot/bin/python - <<'PY'
import json
from pathlib import Path
d = Path("artifacts/export")
m = json.loads((d / "manifest.json").read_text())
assert m["origin"] == "fresh_checkpoint_aot"
assert m["delegates"] == ["VgfBackend"] and not m["operators"]
assert m["external_input"] and m["external_output"]
assert len(m["bias_encoding"]) == 14
assert (d / "model.vgf").read_bytes() in (d / "model.pte").read_bytes()
for key in ("inputs", "outputs"):
    for t in m["contract"][key]:
        print(key, t["dtype"], t["shape"])
PY
```

```output
inputs int8 [1, 12, 544, 960]
outputs int8 [1, 36, 136, 240]
outputs int8 [1, 4, 544, 960]
```

The network uses a padded height of 544 for the 540-line render. The logical shapes use channels first, while the physical storage uses channels last. The outputs hold kernel prediction parameters and temporal data. A single VGF delegate and an empty operator list confirm that the exported plan has no portable operator fallback. The PTE container can differ across exports, so check the graph contract and output images.

## Compile the matching shaders

```bash
.aot/bin/python tools/build_shaders.py
```

Expect five `Validated` lines. The script reads the input scale from the export manifest, adjusts a local copy of the preprocessing shader, compiles SPIR-V and validates each module. Reusing a shader compiled with a different quantization scale can change the image even when the graph loads successfully.

## Inspect the export scripts

Follow the dataset digest through `fetch_nss_dataset.py`, then inspect the graph checks in `export_fresh.py`. The shader compiler consumes that export’s manifest.

<details>
<summary><code>models/nss-dataset-full-resolution.json</code></summary>

```json
{
  "repository": "Arm/neural-graphics-dataset",
  "revision": "927bc07a1ad28f2a59c3d957d6b2f9e0f036fadb",
  "source_path": "nss/test/test_full_resolution_sample.safetensors",
  "path": "artifacts/nss-reference/dataset/test-full-resolution.safetensors",
  "sha256": "75ba4530e52c292c61919e18150dfc0c316a69dcecc128511cf8c3e3959b4152",
  "bytes": 2799377044,
  "source_url": "https://huggingface.co/datasets/Arm/neural-graphics-dataset/resolve/927bc07a1ad28f2a59c3d957d6b2f9e0f036fadb/nss/test/test_full_resolution_sample.safetensors?download=true"
}
```

</details>

<details>
<summary><code>tools/build_shaders.py</code></summary>

```python
# SPDX-License-Identifier: Apache-2.0
"""Compile the pinned NSS shaders with the exported input quantization scale."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess

root = Path(__file__).resolve().parents[1]
assets = root / "artifacts/nss-reference"
sources = root / ".cache/shader-source"
output = root / "artifacts/shaders"
sources.mkdir(parents=True, exist_ok=True)
output.mkdir(exist_ok=True)
for entry in json.loads((assets / "assets.json").read_text())["files"]:
    path = Path(entry["path"])
    if path.parent != Path("scenario") or path.suffix not in {".h", ".vert", ".comp", ".frag"}:
        continue
    file = assets / "assets" / path
    if hashlib.sha256(file.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError(f"Unexpected content in {path}")
    shutil.copyfile(file, sources / path.name)

manifest = json.loads((root / "artifacts/export/manifest.json").read_text())
scale = manifest["qparams"]["inputs"][0]["scale"]
header = sources / "1_pre_process_shared.h"
text = header.read_text()
old = "half2(1.0 / 0.003908163867890835, -128.0)"
if text.count(old) != 1 or scale != 0.003912401385605335:
    raise ValueError("Unexpected shader or input scale")
header.write_text(text.replace(old, f"half2(1.0 / {scale}, -128.0)"))
validator = Path.home() / "Library/Android/sdk/ndk/30.0.15729638/shader-tools/darwin-x86_64/spirv-val"
for name, flags in {
    "0_depth_scatter_init.comp": [],
    "0_depth_scatter.comp": [],
    "fullscreen_triangle.vert": [],
    "1_pre_process.frag": ["-DNSS_V1_FULL_RES_LUMA_DERIVATIVE=1", "-DNSS_V1_HALF_RES_LUMA_DERIVATIVE=0"],
    "3_post_process.frag": ["-DNSS_V1_SHARP_THETA=1"],
}.items():
    dest = output / (name + ".spv")
    subprocess.run(["glslc", "--target-env=vulkan1.2", "-O", "-I", sources,
                    *flags, sources / name, "-o", dest], check=True)
    subprocess.run([validator, "--target-env", "vulkan1.2", dest], check=True)
    print("Validated", dest.name)
```

</details>

<details>
<summary><code>tools/export_fresh.py</code></summary>

```python
#!/usr/bin/env python3
"""Compile published NSS High QAT weights to a fresh VGF-backed ExecuTorch PTE.

Uses an isolated ET 1.6.0 / torch 2.15.0 / Model Converter 0.11.0 environment. It never copies a published VGF
into the output. Published VGF constants are used only to audit QAT loading.
"""
import argparse
import copy
import hashlib
import importlib.metadata
import json
import logging
import os
from pathlib import Path
import subprocess
import time
import sys

import torch
from nss_core import ASSETS, INPUT_SCALE, OUTPUT_SCALE, ROOT, core, sha


def attribute(module, name):
    value = module
    for part in name.split("."):
        value = getattr(value, part)
    return value


def explicit_bias_encoding(model, proof):
    """Make the published INT32 convolution-bias encoding explicit for TOSA.

    The older QAT checkpoint stores FP32 bias parameters. ET 1.5 INT-only
    partitioning requires bias DQ nodes. Derive scale = input_scale*weight_scale
    and round once, exactly as in the published VGF constant audit.
    """
    model = copy.deepcopy(model)
    graph = model.graph
    rows = []
    for node in list(graph.nodes):
        if node.op != "call_function" or node.target != torch.ops.aten.conv2d.default:
            continue
        inp, weight, bias = node.args[:3]
        assert inp.target == torch.ops.quantized_decomposed.dequantize_per_tensor.default
        assert weight.target == torch.ops.quantized_decomposed.dequantize_per_channel.default
        assert bias.op == "get_attr" and weight.args[1].op == "get_attr"
        assert weight.args[3] == 0 and weight.args[6] == torch.int8
        fp_bias = attribute(model, bias.target).detach()
        scales = attribute(model, weight.args[1].target).detach() * inp.args[1]
        assert scales.shape == fp_bias.shape and torch.all(scales > 0)
        rounded = torch.round(fp_bias / scales)
        assert torch.isfinite(rounded).all()
        assert rounded.min() >= -(2**31) and rounded.max() < 2**31
        integer = rounded.to(torch.int32)
        names = [f"_nx_bias_{len(rows)}_{suffix}" for suffix in ("int32", "scale", "zp")]
        for name, tensor in zip(names, [integer, scales, torch.zeros_like(integer, dtype=torch.int64)]):
            model.register_buffer(name, tensor.contiguous())
        with graph.inserting_before(node):
            args = [graph.get_attr(name) for name in names]
            dequant = graph.call_function(torch.ops.quantized_decomposed.dequantize_per_channel.default,
                args=(*args, 0, -(2**31), 2**31-1, torch.int32))
        node.args = (*node.args[:2], dequant, *node.args[3:])
        rows.append({"bias": bias.target, "scale_rule": "input scale * per-channel weight scale",
                     "int32_sha256": hashlib.sha256(integer.numpy().astype("<i4").tobytes()).hexdigest(),
                     "max_abs_rounding_error": float((integer * scales - fp_bias).abs().max())})
    assert len(rows) == 14, f"Expected 14 convolutions, found {len(rows)}"
    graph.eliminate_dead_code();graph.lint();model.recompile()
    assert [r["int32_sha256"] for r in rows] == [r["bias_sha256"] for r in proof]
    return model, rows


def inspect(binary):
    from executorch.exir._serialize._program import deserialize_pte_binary
    from executorch.exir.schema import ScalarType
    program = deserialize_pte_binary(binary).program
    assert len(program.execution_plan) == 1
    plan = program.execution_plan[0]
    assert plan.name == "forward"
    contract = {"delegates": [d.id for d in plan.delegates], "operators": [o.name for o in plan.operators]}
    for direction in ["inputs", "outputs"]:
        contract[direction] = []
        for i in getattr(plan, direction):
            tensor = plan.values[i].val
            assert tensor.scalar_type == ScalarType.CHAR
            contract[direction].append({"dtype": "int8", "shape": list(tensor.sizes), "dim_order": list(tensor.dim_order)})
    assert contract["delegates"] == ["VgfBackend"] and not contract["operators"], contract
    payload = bytes(program.backend_delegate_data[plan.delegates[0].processed.index].data)
    return contract, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/export")
    parser.add_argument("--external-input", action="store_true", help="Leave input storage to the caller for borrowed-host NSS I/O")
    parser.add_argument("--external-output", action="store_true", help="Leave both output allocations to the caller")
    args = parser.parse_args()
    out = args.output.resolve();out.mkdir(parents=True, exist_ok=False)
    os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")
    logging.basicConfig(level=logging.INFO)
    from torchao.quantization.pt2e.quantize_pt2e import convert_pt2e
    from executorch.backends.arm.vgf import VgfCompileSpec, VgfPartitioner
    from executorch.exir import to_edge_transform_and_lower, ExecutorchBackendConfig
    from executorch.exir.passes import MemoryPlanningPass
    from executorch.exir.passes.quantize_io_pass import quantize_input, quantize_output
    import executorch.kernels.quantized
    assert importlib.metadata.version("executorch") == "1.6.0"
    source_pins = {"executorch_wheel": "1.6.0",
                   "neural-graphics-model-gym": "fc5fdaf6caf0ff179b1be334c61be0503f0a5f81"}
    assert importlib.metadata.version("ai_ml_sdk_model_converter")=="0.11.0"
    assert torch.__version__.split("+")[0]=="2.15.0"
    assets_manifest = json.loads((ASSETS.parent / "assets.json").read_text())
    assert assets_manifest["gym_revision"] == source_pins["neural-graphics-model-gym"]
    gym = ROOT / ".cache/src/neural-graphics-model-gym"
    torch.set_num_threads(4)
    started = time.monotonic()
    report = {"status": "compiling", "executorch_version": "1.6.0", "torch_version": torch.__version__,
              "origin": "fresh_checkpoint_aot", "checkpoint_sha256": sha(ASSETS / "nss_v1_0_1_high_int8.pt"),
              "source_revision": json.loads((ASSETS.parent / "assets.json").read_text())["model_revision"],
              "source_pins": source_pins,
              "external_input": args.external_input, "external_output": args.external_output,
              "assets_manifest_sha256": sha(ASSETS.parent / "assets.json"),
              "gym_python_source_sha256": {str(p.relative_to(gym)): sha(p) for p in sorted((gym / "src").rglob("*.py"))},
              "torchao_version": importlib.metadata.version("torchao"),
              "scope": "Published frozen QAT checkpoint -> torch.export -> TOSA INT -> model-converter -> VGF -> ET PTE. No training or calibration. Android validation pending."}
    manifest = out / "manifest.json"
    def save(): manifest.write_text(json.dumps(report, indent=2) + "\n")
    save()
    try:
        print("Load and audit published QAT state", flush=True)
        proof_path = out / "qat-compatibility.json"
        reference = convert_pt2e(core("qat", proof_output=proof_path))
        proof = json.loads(proof_path.read_text())["compiled_constants"]
        model, bias_rows = explicit_bias_encoding(reference, proof)
        report["bias_encoding"] = bias_rows
        sample = torch.zeros(1,12,544,960).contiguous(memory_format=torch.channels_last)
        ep = torch.export.export(model, (sample,), strict=True)
        torch.export.save(ep, out / "reference.pt2")
        (out / "export-code.txt").write_text(ep.module().code)
        spec = VgfCompileSpec("TOSA-1.0+INT")
        intermediates = out / "aot";intermediates.mkdir()
        spec.dump_intermediate_artifacts_to(str(intermediates))
        print("Compile fresh TOSA and VGF", flush=True)
        edge = to_edge_transform_and_lower(ep, partitioner=[VgfPartitioner(spec)])
        program = edge.exported_program()
        (out / "lowered-code.txt").write_text(program.module().code)
        def qdict(q):
            scale,zp,lo,hi,dtype=q
            return {"scale":float(scale),"zero_point":int(zp),"qmin":int(lo),"qmax":int(hi),"dtype":str(dtype)}
        qparams = {"inputs": [qdict(quantize_input(program, 0))],
                   "outputs": [qdict(quantize_output(program, i)) for i in range(2)]}
        assert qparams["inputs"] == [{"scale": INPUT_SCALE, "zero_point": -128, "qmin": -128, "qmax": 127, "dtype": "torch.int8"}]
        assert qparams["outputs"] == [{"scale": OUTPUT_SCALE, "zero_point": -127, "qmin": -127, "qmax": 127, "dtype": "torch.int8"}] * 2
        program.graph_module.graph.eliminate_dead_code();program.graph_module.recompile()
        binary = edge.to_executorch(config=ExecutorchBackendConfig(
            extract_delegate_segments=False,
            memory_planning_pass=MemoryPlanningPass(alloc_graph_input=not args.external_input, alloc_graph_output=not args.external_output))).buffer
        from executorch.exir._serialize._program import deserialize_pte_binary
        plan = deserialize_pte_binary(binary).program.execution_plan[0]
        assert all((plan.values[i].val.allocation_info is None) == args.external_input for i in plan.inputs)
        assert all((plan.values[i].val.allocation_info is None) == args.external_output for i in plan.outputs)
        contract, payload = inspect(binary)
        from package_nss_pte import graph_contract
        physical = graph_contract(payload)
        for kind in ["inputs", "outputs"]:
            for logical, actual in zip(contract[kind], physical[kind], strict=True):
                assert logical["dim_order"] == [0, 2, 3, 1]
                assert [logical["shape"][i] for i in logical["dim_order"]] == actual["shape"]
                assert actual["dtype"] == "int8" and actual["dim_order"] == [0, 1, 2, 3]
        (out / "model.pte").write_bytes(binary);(out / "model.vgf").write_bytes(payload)
        report.update(status="compiled_android_validation_pending", contract=contract, vgf_contract=physical, qparams=qparams,
                      pte_sha256=sha(out / "model.pte"), source_vgf_sha256=sha(out / "model.vgf"),
                      delegates=contract["delegates"], operators=contract["operators"],
                      quantization=json.loads((ASSETS / "nss_v1_0_1_high_int8_metadata.json").read_text()),
                      converter_version=subprocess.check_output([str(Path(sys.executable).parent / "model-converter"),"--version"], text=True).strip(),
                      recipe_sha256=sha(__file__), core_recipe_sha256=sha(ROOT / "tools/nss_core.py"),
                      compilation_seconds=time.monotonic()-started)
        report["files"] = {str(p.relative_to(out)):sha(p) for p in out.rglob("*") if p.is_file() and p != manifest}
        print(json.dumps({"status":report["status"],"contract":contract,"seconds":report["compilation_seconds"]}),flush=True)
    except BaseException as e:
        report.update(status="failed", error=str(e));raise
    finally: save()


if __name__ == "__main__": main()
```

</details>

<details>
<summary><code>tools/fetch_nss_dataset.py</code></summary>

```python
#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fetch and verify the pinned full-resolution NSS capture for a fresh workspace."""
import hashlib
import json
from pathlib import Path
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "models/nss-dataset-full-resolution.json"
RECEIPT = ROOT / "artifacts/nss-reference/dataset-full-resolution.json"


def verify(path, expected):
    digest = hashlib.sha256()
    count = 0
    with path.open("rb") as stream:
        while chunk := stream.read(8 * 1024 * 1024):
            digest.update(chunk)
            count += len(chunk)
    if count != expected["bytes"] or digest.hexdigest() != expected["sha256"]:
        raise ValueError(f"Capture size/hash mismatch: {path}")


def main():
    expected = json.loads(SOURCE.read_text())
    target = ROOT / expected["path"]
    if not target.resolve().is_relative_to((ROOT / "artifacts/nss-reference").resolve()):
        raise ValueError("Capture path escapes the reference asset directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        verify(target, expected)
        print("Verified existing capture:", target, flush=True)
    else:
        partial = target.with_suffix(target.suffix + ".partial")
        if partial.exists():
            raise FileExistsError(f"Incomplete download exists: {partial}; remove it after inspection to retry")
        try:
            with urllib.request.urlopen(expected["source_url"], timeout=120) as response, partial.open("xb") as output:
                while chunk := response.read(8 * 1024 * 1024):
                    output.write(chunk)
            verify(partial, expected)
            partial.replace(target)
            print("Downloaded and verified capture:", target, flush=True)
        except BaseException:
            # Retain the partial download for inspection; never claim it is a usable capture.
            raise
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    if RECEIPT.exists() and json.loads(RECEIPT.read_text()) != expected:
        raise ValueError(f"Existing dataset receipt differs: {RECEIPT}")
    RECEIPT.write_text(json.dumps(expected, indent=2) + "\n")
    print("Dataset receipt:", RECEIPT, flush=True)


if __name__ == "__main__":
    main()
```

</details>

<details>
<summary><code>tools/nss_core.py</code></summary>

```python
# SPDX-License-Identifier: Apache-2.0
"""Pinned NSS cores and an audited compatibility mapping for published QAT state.

No calibration or training is performed. Observer identities are mapped by their
position in the convolution/upsample/concat graph, not tensor shape matching.
"""
import copy
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / ".cache/nss-python"), str(ROOT / ".cache/src/neural-graphics-model-gym/src")]
import torch
from ng_model_gym.usecases.nss.model.model_v1 import NSSV1Model
from validate_nss_reference import params

ASSETS = ROOT / "artifacts/nss-reference/assets"
INPUT_SCALE = 0.003912401385605335
OUTPUT_SCALE = 0.003937007859349251
# Execution order from the pinned AutoEncoderV1.forward; KPN precedes decoder 1.
LAYERS = [*(f"conv2d_{i}" for i in range(9)), "kpn_params", "conv2d_9", "conv2d_10", "conv2d_11", "temporal_params_out_conv"]
INPUT_OBSERVERS = [0, 3, 6, 9, 12, 15, 18, 22, 26, 29, 34, 38, 41, 45]
WEIGHT_OBSERVERS = [1, 4, 7, 10, 13, 16, 19, 23, 27, 30, 35, 39, 42, 46]
# Newer export lifts all parameters before activations and therefore renumbers
# observers. Old numbering also reserves unused slots for unquantized biases.
OBSERVER_MAP = dict(enumerate([0, 1, 3, 4, 6, 7, 9, 10, 12, 13, 15, 16, 18, 19,
                              21, 22, 23, 25, 26, 27, 29, 30, 32, 33, 34, 35,
                              37, 38, 39, 41, 42, 44, 45, 46, 48, 49]))


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def checkpoint(quantized):
    name = "nss_v1_0_1_high_" + ("int8" if quantized else "fp32") + ".pt"
    manifest = json.loads((ASSETS.parent / "assets.json").read_text())
    expected = next(x["sha256"] for x in manifest["files"] if x["path"] == name)
    assert sha(ASSETS / name) == expected
    return torch.load(ASSETS / name, weights_only=True, map_location="cpu")["model_state_dict"]


def verify_constants(state):
    graph = ASSETS / "scenario/assets/960x540_1920x1080/2_nss-960x540-v1_0_1.vgf"
    raw = graph.read_bytes()
    assert sha(graph) == "6c3ac39dd496d28d8b0f3bb54cd8314d73ad95cc78f46c825cd0a19ad179b9f5"
    offset, size = struct.unpack_from("<QQ", raw, 64)
    constants = raw[offset:offset + size]
    sys.path.insert(0, str(ROOT / ".cache/nss-vgf-schema"))
    from VGF.ModuleTable import ModuleTable
    from VGF.SPIRV import SPIRV
    mo, ms = struct.unpack_from("<QQ", raw, 16)
    modules = ModuleTable.GetRootAs(raw[mo:mo+ms], 0)
    assert modules.ModulesLength() == 1
    table = modules.Modules(0).Code()
    spv = SPIRV(); spv.Init(table.Bytes, table.Pos)
    words = spv.WordsAsNumpy().tolist()
    assert words[0] == 0x07230203
    scalars, composites = {}, {}
    index = 5
    while index < len(words):
        count, opcode = words[index] >> 16, words[index] & 65535
        assert count > 0 and index + count <= len(words)
        operands = words[index+1:index+count]
        if opcode == 43 and len(operands) == 3:  # OpConstant
            scalars[operands[1]] = operands[2]
        if opcode == 44 and all(x in scalars for x in operands[2:]):  # OpConstantComposite
            composites[operands[1]] = struct.pack('<'+'I'*len(operands[2:]), *(scalars[x] for x in operands[2:]))
        index += count
    rows = []
    for index, (name, iq, wq) in enumerate(zip(LAYERS, INPUT_OBSERVERS, WEIGHT_OBSERVERS)):
        prefix = "autoencoder."
        weight = state[prefix + f"_param_constant{index*2}"]
        bias = state[prefix + f"_param_constant{index*2+1}"]
        scale = state[prefix + f"activation_post_process_{wq}.scale"]
        input_scale = state[prefix + f"activation_post_process_{iq}.scale"].item()
        assert torch.count_nonzero(state[prefix + f"activation_post_process_{wq}.zero_point"]) == 0
        qw = torch.round(weight / scale[:, None, None, None]).clamp(-127,127).to(torch.int8)
        wb = qw.permute(0,2,3,1).contiguous().numpy().tobytes()
        qb = torch.round(bias / (scale * input_scale)).to(torch.int32).numpy().astype("<i4").tobytes()
        wp, bp = constants.find(wb), constants.find(qb)
        inline_bias = next((i for i, value in composites.items() if value == qb), None)
        assert wp >= 0 and (bp >= 0 or inline_bias is not None), (name, "weight", wp, "bias", bp)
        rows.append({"layer":name, "input_observer":iq, "weight_observer":wq,
                     "weight_constant_offset":wp, "bias_constant_offset":bp,
                     "bias_spirv_composite_id":inline_bias,
                     "weight_sha256":hashlib.sha256(wb).hexdigest(), "bias_sha256":hashlib.sha256(qb).hexdigest()})
    # Shared concatenation and resize domains must preserve checkpoint scales.
    for group in [(21,22),(12,25,26),(29,34),(6,37,38),(44,45)]:
        for field in ["scale","zero_point"]:
            values=[state[f"autoencoder.activation_post_process_{i}.{field}"] for i in group]
            assert all(torch.equal(values[0],v) for v in values)
    return rows


def core(variant="qat", *, proof_output=None):
    model = NSSV1Model(params()).eval()
    if variant == "original_fp32":
        model.load_state_dict(checkpoint(False), strict=True)
        return model.autoencoder
    state = checkpoint(True)
    proof = verify_constants(state)
    if variant == "qat_weights_fp32":
        remapped = {}
        for index, name in enumerate(LAYERS):
            for j, suffix in enumerate(["weight", "bias"]):
                remapped[f"autoencoder.{name}.conv2d.{suffix}"] = state[f"autoencoder._param_constant{2*index+j}"]
        model.load_state_dict(remapped, strict=True)
        return model.autoencoder
    assert variant == "qat"
    model.quantize_modules((torch.zeros(1,12,32,32),))
    graph = model.autoencoder
    # ET 1.5 adds general output observers after the existing fixed sigmoid
    # observers. The released QAT graph ends at the fixed observers. Remove only
    # these two identity-domain duplicates, checking their exact graph position.
    removed = []
    for extra, previous in [(36,23),(37,35)]:
        name=f"activation_post_process_{extra}"
        node=next(n for n in graph.graph.nodes if n.op=="call_module" and n.target==name)
        assert node.args[0].op=="call_module" and node.args[0].target==f"activation_post_process_{previous}"
        assert len(node.users)==1 and next(iter(node.users)).op=="output"
        node.replace_all_uses_with(node.args[0]);graph.graph.erase_node(node)
        delattr(graph,name);removed.append(name)
    graph.graph.lint();graph.recompile()
    convs=[n for n in graph.graph.nodes if n.op=="call_function" and n.target==torch.ops.aten.conv2d.default]
    assert len(convs)==14
    for i,node in enumerate(convs):
        weight=node.args[1]
        assert weight.op=="call_module" and OBSERVER_MAP[int(weight.target.rsplit('_',1)[1])]==WEIGHT_OBSERVERS[i]
        assert weight.args[0].op=="get_attr" and weight.args[0].target==LAYERS[i]+".conv2d.weight"
        inp=node.args[0]
        assert inp.op=="call_module" and OBSERVER_MAP[int(inp.target.rsplit('_',1)[1])]==INPUT_OBSERVERS[i]
    mapped={};used=set();mapping={}
    for key in graph.state_dict():
        if key.startswith("activation_post_process_"):
            prefix, suffix = key.split(".",1)
            source=f"autoencoder.activation_post_process_{OBSERVER_MAP[int(prefix.rsplit('_',1)[1])]}.{suffix}"
        else:
            name, suffix=key.split(".conv2d.")
            source=f"autoencoder._param_constant{2*LAYERS.index(name)+(suffix=='bias')}"
        mapped[key]=state[source];used.add(source);mapping[key]=source
    assert used==set(state), (set(state)-used, used-set(state))
    graph.load_state_dict(mapped,strict=True)
    # Preserve loaded scale/zero-point buffers: never recalibrate on test data.
    model._eval()
    output=Path(proof_output) if proof_output is not None else ASSETS.parent/"qat-compatibility.json"
    output.write_text(json.dumps({"status":"strict_loaded_with_all_checkpoint_state_consumed",
        "checkpoint_sha256":sha(ASSETS/"nss_v1_0_1_high_int8.pt"), "mapping":mapping,
        "removed_new_output_observers":removed,"compiled_constants":proof,
        "graph_code":graph.code,"recipe_sha256":sha(__file__),
        "scope":"All 14 quantized convolution weights and biases match published VGF constants. No calibration or training. Numerical output comparison remains required."},indent=2)+'\n')
    return graph
```

</details>

<details>
<summary><code>tools/package_nss_pte.py</code></summary>

```python
# SPDX-License-Identifier: Apache-2.0
import struct, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def graph_contract(data):
    schema = ROOT / ".cache/src/vgf-lib-0.11.0/schema/vgf.fbs"
    generated = ROOT / ".cache/nss-vgf-schema"
    generated.mkdir(parents=True, exist_ok=True)
    subprocess.run(["flatc", "--python", "-o", str(generated), str(schema)], check=True)
    sys.path.insert(0, str(generated))
    from VGF.ModelSequenceTable import ModelSequenceTable
    from VGF.ModelResourceTable import ModelResourceTable
    assert data[:4] == b"VGF1" and len(data) >= 128
    so, ss = struct.unpack_from("<QQ", data, 32)
    mo, ms = struct.unpack_from("<QQ", data, 48)
    assert so + ss <= len(data) and mo + ms <= len(data)
    seq = ModelSequenceTable.GetRootAs(data[so:so + ss], 0)
    mrt = ModelResourceTable.GetRootAs(data[mo:mo + ms], 0)
    assert seq.SegmentsLength() == 1
    result = {}
    for direction in ["Inputs", "Outputs"]:
        tensors = []
        for index in range(getattr(seq, direction + "Length")()):
            binding = getattr(seq, direction)(index)
            resource = mrt.MrtEntry(binding.MrtIndex())
            assert resource.VkFormat() == 14, "Expected VK_FORMAT_R8_SINT"
            description = resource.Description()
            assert description.StridesLength() == 0, "Explicit-stride VGF requires separate handling"
            tensors.append({"shape": description.ShapeAsNumpy().tolist(), "dtype": "int8",
                            "dim_order": [0, 1, 2, 3], "binding": binding.Binding()})
        result[direction.lower()] = tensors
    assert [x["binding"] for x in result["inputs"]] == [0]
    assert [x["binding"] for x in result["outputs"]] == [1, 2]
    return result
```

</details>

<details>
<summary><code>tools/prepare_nss_accuracy_sequence.py</code></summary>

```python
# SPDX-License-Identifier: Apache-2.0
"""Copy raw official capture slices; all format conversion/preprocessing runs on Android."""
import argparse
import hashlib
import json
from pathlib import Path
from safetensors import safe_open

ROOT=Path(__file__).resolve().parents[1]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--frames',type=int,default=100)
    p.add_argument('--output',type=Path,default=ROOT/'artifacts/nss-sequence-accuracy')
    args=p.parse_args();assert 2<=args.frames<=100
    manifest=json.loads((ROOT/'artifacts/nss-reference/dataset-full-resolution.json').read_text())
    source=ROOT/manifest['path'];assert sha(source)==manifest['sha256']
    out=args.output;out.mkdir(exist_ok=False)
    frames=[];last_sequence=None
    with safe_open(source,framework='np') as data,(out/'capture.bin').open('wb') as stream:
        for index in range(args.frames):
            offset=stream.tell()
            for key,shape,dtype in [('colour_linear',(1,3,540,960),'float16'),('depth',(1,1,540,960),'float32'),('motion_lr',(1,2,540,960),'float16')]:
                tensor=data.get_slice(key)[index:index+1]
                assert tensor.shape==shape and str(tensor.dtype)==dtype
                stream.write(tensor.tobytes())
            metadata={dest:data.get_slice(key)[index:index+1].reshape(-1).tolist() for key,dest in
                      [('jitter','jitter_yx'),('depth_params','depth_params'),('render_size','render_size_yx')]}
            metadata['exposure_log']=float(data.get_slice('exposure')[index,0])
            seq=int(data.get_slice('seq')[index,0])
            frames.append({'source_format':'safetensors_chw_raw','capture':'capture.bin','offset':offset,
                'metadata':metadata,'dataset_frame':index,'sequence_id':seq,'reset':seq!=last_sequence,
                'exposure_override_log':2.0,'save':False,'save_linear':True})
            last_sequence=seq
    sequence={'schema_version':1,'profile':'nss_v1_0_1_high_960x540','frames':frames,
              'scope':f'{args.frames} consecutive real test frames with independent per-backend recurrent history. Exposure override log=2 matches Model Gym reference config. No ground truth enters inference.'}
    (out/'sequence.json').write_text(json.dumps(sequence,indent=2)+'\n')
    report={'status':'raw_capture_ready','dataset':manifest,'frame_count':args.frames,
            'host_processing':'Unmodified CHW tensor bytes copied from verified safetensors. Android packs colour/motion, builds push constants, runs pre/inference/postprocessing.',
            'files':{n:sha(out/n) for n in ['capture.bin','sequence.json']},'recipe_sha256':sha(Path(__file__))}
    (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(out)

if __name__=='__main__':main()
```

</details>

<details>
<summary><code>tools/prepare_nss_assets.py</code></summary>

```python
#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fetch only pinned NSS v1.0.1 High assets and verify upstream file hashes."""
import hashlib
import io
import json
from pathlib import Path
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MODEL_REV = "a8ed73709fc821f2b50c35455aeb708b9a89c096"
GYM_REV = "fc5fdaf6caf0ff179b1be334c61be0503f0a5f81"
ASSETS = ROOT / "artifacts/nss-reference/assets"
GYM = ROOT / ".cache/src/neural-graphics-model-gym"


def host_source(name, data):
    """Defer the CUDA-only dependency for upstream's native Torch CPU path."""
    if name != "src/ng_model_gym/core/model/shaders/slang_utils.py":
        return data
    source = data.decode()
    assert source.count("import slangtorch\n") == 1
    assert source.count("from .slang_function_wrapper import convert_slang_wrapped_function\n") == 1
    source = source.replace("import slangtorch\n", "")
    source = source.replace("from .slang_function_wrapper import convert_slang_wrapped_function\n", "")
    marker = "    shader_path = files(shader_dir) / shader_file\n"
    assert source.count(marker) == 1
    source = source.replace(marker, "    # Optional CUDA backend; CPU Torch preprocessing does not need Slang.\n"
                            "    import slangtorch\n"
                            "    from .slang_function_wrapper import convert_slang_wrapped_function\n\n" + marker)
    return source.encode()


def fetch(url):
    with urllib.request.urlopen(url, timeout=90) as response:
        return response.read()


def git_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def selected(path):
    if path in {"README.md", "LICENSE", "Arm_AI_Model_Community_License_v1_0_PRE-1154.pdf",
                "third_party_licenses_and_copyright_notices.txt"}:
        return True
    if path.startswith("nss_v1_0_1_high_"):
        return True
    return (path.startswith("scenario/") and not any(
        part in path for part in ["_low_fragment", "_mid_fragment", "2_nss-480x270"]))


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    tree_url = f"https://huggingface.co/api/models/Arm/neural-super-sampling/tree/{MODEL_REV}?recursive=true&expand=false"
    tree = json.loads(fetch(tree_url))
    records = []
    for entry in tree:
        name = entry["path"]
        if entry["type"] != "file" or not selected(name):
            continue
        target = ASSETS / name
        assert target.resolve().is_relative_to(ASSETS.resolve())
        url = f"https://huggingface.co/Arm/neural-super-sampling/resolve/{MODEL_REV}/{name}"
        data = target.read_bytes() if target.is_file() else fetch(url)
        digest = hashlib.sha256(data).hexdigest()
        if "lfs" in entry:
            assert digest == entry["lfs"]["oid"], name
        else:
            assert git_sha(data) == entry["oid"], name
        assert len(data) == entry["size"], name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file():
            target.write_bytes(data)
        records.append({"path": name, "bytes": len(data), "sha256": digest, "url": url})
        print("Verified", name, flush=True)

    gym_tree = json.loads(fetch(f"https://api.github.com/repos/arm/neural-graphics-model-gym/git/trees/{GYM_REV}?recursive=1"))
    assert not gym_tree.get("truncated")
    expected = {x["path"]: x["sha"] for x in gym_tree["tree"] if x["type"] == "blob"}
    archive = fetch(f"https://api.github.com/repos/arm/neural-graphics-model-gym/tarball/{GYM_REV}")
    verified = 0
    adjustments = []
    # Extract regular tracked files only, after verifying each upstream Git blob.
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for member in tar:
            if not member.isfile():
                continue
            name = member.name.split("/", 1)[1]
            target = GYM / name
            assert target.resolve().is_relative_to(GYM.resolve()), name
            data = tar.extractfile(member).read()
            assert git_sha(data) == expected[name], name
            original = data
            data = host_source(name, data)
            if data != original:
                adjustments.append({"path": name,
                    "upstream_sha256": hashlib.sha256(original).hexdigest(),
                    "local_sha256": hashlib.sha256(data).hexdigest(),
                    "change": "Defer optional Slang imports until the CUDA shader loader is called; no model arithmetic changes."})
            if target.exists():
                assert target.read_bytes() in (original, data), f"Refusing to overwrite changed source: {name}"
                if target.read_bytes() == original and original != data:
                    target.write_bytes(data)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            verified += 1
    report = {"status": "verified", "model_revision": MODEL_REV, "gym_revision": GYM_REV,
              "gym_source_files_verified": verified, "files": records,
              "host_source_adjustments": adjustments,
              "scope": "Published High reference assets only; no device execution or quality claim."}
    (ASSETS.parent / "assets.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified {len(records)} NSS assets and {verified} Model Gym source files.")


if __name__ == "__main__":
    main()
```

</details>

<details>
<summary><code>tools/validate_nss_reference.py</code></summary>

```python
# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
from ng_model_gym.core.config.config_model import ConfigModel
ROOT = Path(__file__).resolve().parents[1]

def params():
    config = json.loads((ROOT / ".cache/src/neural-graphics-model-gym/src/ng_model_gym/usecases/nss/configs/nss_v1_template.json").read_text())
    config["model"].update(processing_backend="torch", gt_history_augmentation=False)
    config["dataset"]["path"] = {key: str(ROOT / "artifacts/nss-reference/dataset")
                                  for key in ["train", "validation", "test"]}
    return ConfigModel.model_validate(config)
```

</details>
