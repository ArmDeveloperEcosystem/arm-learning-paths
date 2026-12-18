---
title: Locate quantization error in Google Model Explorer
description: Display the FP32 graph with INT8 error overlays in Google Model Explorer and inspect the operations that contribute to each layer's output.
weight: 5
layout: "learningpathall"
---

## Open the assessment in Model Explorer

Reading JSON metrics works for two layers. However, it becomes hard to follow in larger models with hundreds of operations. Google Model Explorer overlays those same quantization metrics directly onto the exported FP32 graph. This helps you see how errors flow between connected layers.

Make a working copy of the example from earlier so that you can add the visualization call without editing the original:

```bash
cp examples/arm/vgf_quantization_sensitivity_toy_example.py inspect_layers.py
```

Use a text editor to open `inspect_layers.py`. 

Inside `main()`, find the call to `assess_vgf_quantization_across_graph()`. Insert the following lines after its closing parenthesis and before `def build_mixed`, keeping the four-space indentation:

```python
    from executorch.backends.arm.vgf.quantization_visualization import (
        visualize_vgf_quantization_assessment,
    )

    visualize_vgf_quantization_assessment(fp32, assessment)
```

Run your copy from the repository root:

```bash
python inspect_layers.py
```

The output is similar to:

```output
No running server found. Will start a new server.
Loading extensions...

Loaded 8 adapters:
 - TFLite adapter (Flatbuffer)
 - TFLite adapter (MLIR)
 - TF adapter (MLIR)
 - TF adapter (direct)
 - GraphDef adapter
 - Pytorch adapter (exported program)
 - MLIR adapter
 - JSON adapter

Starting Model Explorer server at:
http://localhost:8080/?data=%7B%22models%22%3A%20%5B%7B%22url%22%3A%20%22graphs%3A//vgf_quantization/0%22%7D%5D%2C%20%22nodeData%22%3A%20%5B%22node_data%3A//Error%20%28MSE%29/0%22%2C%20%22node_data%3A//SNR%20%28dB%29/1%22%2C%20%22node_data%3A//Saturation%20%28%25%29/2%22%5D%2C%20%22nodeDataTargets%22%3A%20%5B%22%22%2C%20%22%22%2C%20%22%22%5D%7D

Press Ctrl+C to stop.
```

Model Explorer starts a local web server on port `8080` and opens in your browser. If the browser doesn't open automatically, paste the full `http://localhost:8080/?data=...` URL that's printed in the terminal into your browser. The graph and error overlays then load automatically.

If you're running on a remote machine, forward port `8080` from your local computer over SSH:

```bash
ssh -L 8080:localhost:8080 <user>@<remote-host>
```

Then, open the `http://localhost:8080/?data=...` URL in your local browser.

When Model Explorer opens, look for the `vgf_quantization` graph on the left and **Node data providers** on the right.

![Model Explorer shows two aten.linear operations connected through aten.relu on the left. The right panel lists Error (MSE), SNR (dB), and Saturation (%) with Saturation selected.#center](images/model-explorer.webp "The two-layer model with the saturation overlay active")

## Inspect the output of each linear layer

To inspect the output:

1. Select **SNR (dB)** under **Node data providers**. 
2. Expand `fc1` and `fc2` if they're grouped. 
3. Select the linear operation in each layer and compare its SNR with the values that you recorded.

The graph shows the FP32 operations. The colors show how their outputs differ from the corresponding INT8 results. Follow the connection from `fc1` through `relu` to `fc2`. An error at `fc2` can include error carried forward from `fc1`.

Switch between the other overlays to investigate the same operation:

| Overlay | What to look for |
| --- | --- |
| **Error (MSE)** | A large mean squared error (MSE) indicates a large absolute difference between tensors on average. |
| **Saturation (%)** | A high percentage means many values reach the ends of the quantization range. Check the calibration inputs before concluding that values were clipped. |

Return to **SNR (dB)** and choose a layer to test first.

## Stop Model Explorer and clean up the script

Stop the Model Explorer server with **Ctrl+C**. Then, open `inspect_layers.py` and remove the `visualize_vgf_quantization_assessment(fp32, assessment)` call and its import. After you remove the call, subsequent runs finish without starting the server or opening the browser.

## What you've accomplished and what's next

You've traced a possible source of error through the graph.

Next, you'll test your prediction by changing the precision of one layer at a time.
