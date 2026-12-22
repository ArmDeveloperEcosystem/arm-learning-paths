---
title: Create a reference model
weight: 4

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Start with a small model

In this Learning Path, you’ll use a simple PyTorch model called `AddSigmoid` to demonstrate the ahead-of-time model preparation workflow introduced earlier.

The model performs elementwise addition followed by a sigmoid activation. Its simplicity makes it easier to follow the model through the different stages of preparation and inspect the generated artifacts.

You’ll begin by creating and exporting the PyTorch model.

### Create and export an AddSigmoid model

Create a Python file named `create_reference_model.py`:

```python
import torch


class AddSigmoid(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.sigmoid = torch.nn.Sigmoid()

    def forward(self, x: torch.Tensor, y: torch.Tensor) -> torch.Tensor:
        return self.sigmoid(x + y)


example_inputs = (torch.ones(1, 1, 1, 1), torch.ones(1, 1, 1, 1))

model = AddSigmoid().eval()

with torch.no_grad():
    result = model(*example_inputs)
print(f"Model output: {result.item():.4f}")

exported_model = torch.export.export(model, example_inputs)
graph_module = exported_model.module(check_guards=False)

_ = graph_module.print_readable()

torch.export.save(exported_model, "add_sigmoid.pt2")
print("Wrote: add_sigmoid.pt2")
```

The example uses two tensors of shape `[1, 1, 1, 1]`, each initialized with ones.

The script uses `torch.export.export()` to capture the model as a computational graph. The printed graph shows two operations:

* `torch.ops.aten.add.Tensor` — adds the input tensors.
* `torch.ops.aten.sigmoid.default` — applies the sigmoid activation to the result.

The script also saves the exported model as `add_sigmoid.pt2`. This `.pt2` file contains the PyTorch exported program that will be used in the next step for conversion through the Arm VGF backend. It is not yet the final ExecuTorch `.pte` program.

To create and export the model, run the Python script:

```bash
python create_reference_model.py
```

Verify that the output shows `Model output: 0.8808`, followed by the exported graph containing the `aten.add` and `aten.sigmoid` operations. The final line, `Wrote: add_sigmoid.pt2`, confirms that the exported model was saved successfully. This file is the input to the backend lowering steps that follow.

## What you've accomplished and what's next

You've now created and exported a minimal `AddSigmoid` PyTorch model that you'll use to validate the model preparation workflow.

Next, you'll export this model with the ExecuTorch VGF backend.
