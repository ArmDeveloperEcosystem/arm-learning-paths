---
title: Inspect the model in Model Explorer
weight: 6

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Install Model Explorer and adapters

Use the following commands in your active virtual environment to make sure the Model Explorer and the adapters are installed:

```bash
python -m pip install ai-edge-model-explorer
python -m pip install pte-adapter-model-explorer
python -m pip install tosa-adapter-model-explorer
python -m pip install vgf-adapter-model-explorer
```

Verify that the installed packages have compatible dependencies:

```bash
python -m pip check
```

The command should report `No broken requirements found.`

## Launch Model Explorer

Launch Model Explorer with the TOSA and PTE adapters. The VGF adapter is loaded automatically:

```bash
model-explorer --extensions=tosa_adapter_model_explorer,pte_adapter_model_explorer
```

When Model Explorer opens, click **Select from your computer** and load the following files:

- `executorch-model/output_tag0.tosa.vgf`
- `as-vgf.pte`
- `executorch-model/output_tag0_TOSA-1.0+FP+INT+int4+int16.tosa`

The TOSA artifact will be examined in the next step of this Learning Path.

Click **View selected models** to inspect the generated artifacts.

![Screenshot of the Model Explorer home screen with adapter support enabled for model artifact inspection#center](images/model-explorer-home.webp "Model Explorer home screen")

## Inspect the exported graph

### Inspect the VGF graph

Use the graph selector in the top toolbar to select `output_tag0.tosa.vgf` → `Main`.

Expand `graph_segment_0` to display the `ADD` and `SIGMOID` operations between the two input tensors and the output tensor.

![VGF graph showing ADD and SIGMOID operations inside graph_segment_0#center](images/model-explorer-vgf.webp "VGF graph in Model Explorer")

### Optional: Inspect VGF from the command line

You can also use `vgf_dump` to inspect the generated VGF file from the command line. The tool is provided by the Arm VGF Library, which is installed with the Model Explorer VGF adapter.

Generate a human-readable JSON representation of the VGF file:

```bash
vgf_dump \
  --input executorch-model/output_tag0.tosa.vgf \
  --output executorch-model/output_tag0.json
```

Display the generated JSON file:

```bash
cat executorch-model/output_tag0.json
```

The JSON output describes the VGF structure, including model inputs, outputs, and graph segments. This provides an alternative way to inspect VGF metadata without using the graphical interface.

### Inspect the ExecuTorch program

Use the graph selector in the top toolbar to select `as-vgf.pte` → `forward`.

The graph shows `Graph Inputs → VgfBackend → Graph Outputs`, indicating that the model's computation has been delegated to the Arm VGF backend.

To inspect the VGF graph embedded in the `.pte` program, select `as-vgf.pte (delegates)` → `as-vgf.pte::forward_0_0`. This view shows the delegated VGF graph, including the `ADD` and `SIGMOID` operations. The screenshot below shows the top-level `forward` graph rather than the embedded delegate view.

![ExecuTorch program showing the VgfBackend delegate#center](images/model-explorer-pte.webp "ExecuTorch PTE graph in Model Explorer")

## What you've accomplished and what's next

You've used Model Explorer to inspect the generated VGF artifact and the serialized ExecuTorch `.pte` program. You've verified that the VGF graph contains the expected `ADD` and `SIGMOID` operations and that the ExecuTorch program delegates the computation to the Arm VGF backend. You’ve also learned how to inspect VGF metadata using the optional `vgf_dump` command-line tool.

Next, you'll examine the intermediate TOSA representation to better understand how the model was lowered before conversion to VGF.
