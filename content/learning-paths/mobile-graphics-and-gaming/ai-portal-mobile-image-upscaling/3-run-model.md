---
title: Import and run an Arm AI Portal upscaling model on Android
description: Import RealESR-general-x4v3, upscale a saved photo, inspect detail, and save the output.
weight: 4

### FIXED, DO NOT MODIFY
layout: learningpathall
---

## Run RealESR-general-x4v3 with ExecuTorch

After building and running Photo Upscale, import [RealESR-general-x4v3 INT8](https://developer.arm.com/ai/models/hugging-face/Arm/realesr-general-x4v3-int8-xnnpack-executorch-vivo-x300/realesr-general-x4v3-int8-pte) from the Arm AI Portal.

Run the commands from the project directory in the same terminal session that you used during setup.

{{% notice Note %}}
Arm AI Portal models are hosted on Hugging Face. The `download_model.py` script uses `huggingface_hub` and connects to `https://huggingface.co` by default.
{{% /notice %}}

Set `MODEL_ID` to the repository ID for the RealESR-general-x4v3 model:

{{< tabpane code=true >}}
  {{< tab header="macOS or Linux" language="bash" >}}
export MODEL_ID="Arm/realesr-general-x4v3-int8-xnnpack-executorch-vivo-x300"
  {{< /tab >}}
  {{< tab header="Windows PowerShell" language="powershell" >}}
$MODEL_ID = "Arm/realesr-general-x4v3-int8-xnnpack-executorch-vivo-x300"
  {{< /tab >}}
{{< /tabpane >}}

Download the model:

{{< tabpane code=true >}}
  {{< tab header="macOS or Linux" language="bash" >}}
export MODEL_FILE="$(.hf-venv/bin/python download_model.py \
  --repo-id "$MODEL_ID" \
  --print-path)"

printf 'Model file: %s\n' "$MODEL_FILE"
  {{< /tab >}}
  {{< tab header="Windows PowerShell" language="powershell" >}}
$MODEL_FILE = .\.hf-venv\Scripts\python.exe download_model.py `
  --repo-id "$MODEL_ID" `
  --print-path

Write-Output "Model file: $MODEL_FILE"
  {{< /tab >}}
{{< /tabpane >}}

The downloader retrieves the pinned `realesr-general-x4v3_executorch_optimized.pte`, verifies its SHA-256 checksum, and copies it to `realesr.pte`.

Copy the model to the phone **Downloads** directory:

```console
adb push "$MODEL_FILE" /sdcard/Download/
```

## Copy the sample image to Android

The application repository includes `samples/photo.jpg`, a 96 × 64 copy of the sample street photo of the RealESR-general-x4v3 package. It contains traffic signals, vehicle edges, poles, and road texture to inspect. The source is [Rue Bouvier, Quebec City (17)](https://commons.wikimedia.org/wiki/File:Rue_Bouvier,_Quebec_City_(17).jpg) by Wilfredor, licensed under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Attribution and the pinned source are recorded in `samples/README.md`.

Copy the image to the phone:

```console
adb push samples/photo.jpg /sdcard/Download/
```

To use a different JPEG or PNG image, replace `samples/photo.jpg` in the `adb push` command with its path. You can also skip the copy command and select an image that's already stored on the phone or emulator. Use a photo with dimensions at most 512 × 512 pixels.

## Run photo upscaling

In Photo Upscale:

1. Select **Add or change model** and choose `realesr.pte` from **Downloads**. Keep the application open until it reports **RealESR-general-x4v3 ready · ExecuTorch CPU**.
2. Select **Choose a photo** and choose `photo.jpg` from **Downloads**.
3. Select **Upscale photo**.

The importer identifies the supported model by its checksum and copies it to application-specific storage. You can delete the `.pte` from **Downloads** after import. The imported file remains until you uninstall the application or clear its storage.

The application reports tile progress. It then displays the original and upscaled image, input and output dimensions, model name, and processing time. The sample produces **96 × 64 → 384 × 256**. This 4× upscaling gives 16 times as many pixels.

**Processing time** covers RGB preparation, inference of every tile, blending, and conversion to the output bitmap. It excludes model import, loading and the validation warm-up, photo decoding, screen rendering, and saving. It's a full-image measurement.

![Photo Upscale on an ASUS ROG Phone 6D showing the RealESR-general-x4v3 street-photo output, 96 by 64 input and 384 by 256 output dimensions.#center](images/photo-upscale-result.png)

## Inspect detail and save the image

To inspect image detail and save the image:

1. Select **Inspect detail**.
2. Pinch to zoom and drag to pan, then use **Showing upscaled · switch to original** to compare the same region at the same displayed size.

   Look at traffic signals, vehicle edges, and textures. With photos larger than 128 pixels in either dimension, also check for visible joins between tiles. More pixels don't guarantee more accurate detail because the model can smooth or invent texture.

3. Select **Reset zoom** to return to the fitted view.

4. Select **Close detail**, then **Save image**. Android opens the document picker with a suggested `.png` filename.
5. Choose a location such as **Downloads**, change the filename if needed, and select **Save**.

Open the saved PNG in an image viewer. Verify the following details:

- Image dimensions are **384 × 256**
- Image orientation and colors match the source
- Image detail matches the displayed output

Choose a second, visibly different photo and run again to confirm that the output follows the input.

## What you've accomplished and what's next

You've imported RealESR-general-x4v3, upscaled a saved photo locally on Android, inspected its detail, and saved a PNG.

Next, you'll understand how Photo Upscale works.
