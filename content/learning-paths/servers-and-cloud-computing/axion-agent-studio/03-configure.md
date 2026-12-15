---
title: Configure the local model and images
description: Pin the recorded Gemma configuration, build arm64 application images, and render portable manifests.
weight: 4
layout: learningpathall
---

## Select the recorded model configuration

After preparing the application source, set up the local model.

Use Gemma 4 E4B IT in GGUF `Q4_0` format for all three roles first:

| Setting | Recorded value |
| --- | --- |
| Model file | `gemma-4-E4B-it-Q4_0.gguf` |
| File size | 4,590,807,392 bytes |
| llama.cpp runtime | Build `b11580`, revision beginning `4413a192` |
| Inference threads / batch threads | 4 / 4 per model server |
| Context size | 8,192 tokens |
| Parallel inference slots | 1 per model server |
| GPU layers | 0 |
| Hosted planner | `gemini-3.8-flash`, through Vertex AI |

The SHA-256 of the model file is:

```text
a555b900214b477d8880e7832e0b8925e139b0159640036b09fe472b6f2097f2
```

Review the [model repository and its terms](https://huggingface.co/ggml-org/gemma-4-E4B-it-GGUF/tree/b8093469224f83f5c38f691eb906c380e9e63114). Run the model and image-build steps from the same source checkout with the Python environment active. If you use a separate build host, check out the same `SOURCE_COMMIT` there. Set `LP_WORKDIR` to the checkout on that host and create and activate its Python environment. Use the same `REGION`, `REGISTRY`, and `TAG` values as in your deployment terminal.

Download the pinned model and set `MODEL_FILE`. The downloader retrieves about 4.6 GB and verifies the file size and checksum:

```bash
cd "$LP_WORKDIR"
python -m worker.download_model --model e4b
export MODEL_FILE="$LP_WORKDIR/models/gemma-4-E4B-it-Q4_0.gguf"
```

If your organization supplies the exact pinned file through an approved channel, skip the download command. Set `MODEL_FILE` to the path of that file. 

## Build the arm64 images

Authenticate Docker to your own registry and build with a Buildx builder that supports the target platform:

```bash
cd "$LP_WORKDIR"
mkdir -p .build
gcloud auth configure-docker "$REGION-docker.pkg.dev"
docker buildx inspect --bootstrap

docker buildx build --platform linux/arm64 \
  -f worker/Dockerfile -t "$REGISTRY/worker:$TAG" \
  --metadata-file .build/worker.json --push .
docker buildx build --platform linux/arm64 \
  -f infra/Dockerfile.studio -t "$REGISTRY/studio:$TAG" \
  --metadata-file .build/studio.json --push .
```

Keep the source revision and environment variables from earlier on this build host. The application Dockerfiles resolve arm64 wheels in a builder stage and copy them into the arm64 runtime.

Package the verified model as an init-container image. Stage only the verified model file into a dedicated build context:

```bash
python tools/stage_model.py "$MODEL_FILE"
docker buildx build --platform linux/arm64 \
  -f "$LP_WORKDIR/infra/Dockerfile.model-local" \
  --build-arg "BASE_IMAGE=$REGISTRY/worker:$TAG" \
  --build-arg "MODEL_FILENAME=gemma-4-E4B-it-Q4_0.gguf" \
  -t "$REGISTRY/model:$TAG" --metadata-file .build/model.json \
  --push .build/model
```

The renderer uses the following recorded llama.cpp image digest:

```text
ghcr.io/ggml-org/llama.cpp@sha256:21397f7329ff6fd5705b0bcedcb7e2ce10b5ce97cc12e6564278ac7133523ea6
```

The digest pins the runtime image, while the model checksum pins the weights. Keep build output and image digests with your run evidence. If you use a separate build host, copy its successful `.build/worker.json`, `.build/studio.json`, and `.build/model.json` files. Move them into the same `.build` directory in your deployment checkout before rendering manifests.

## Configure cluster network settings

Run the remaining steps in your deployment terminal from the pinned checkout with its Python environment active. Obtain the primary node, Pod, and Service ranges from the cluster administrator. You'll use one private IPv4 range per category. Each range needs to meet the following criteria:

- Be within RFC 1918 address space (`10.0.0.0/8`, `172.16.0.0/12`, or `192.168.0.0/16`)
- Use a prefix length from `/8` to `/30`
- Be separate from the other ranges

Use the ranges that your cluster uses.

For the API rule, use the destination behind the in-cluster `default/kubernetes` Service after address translation, expressed as one IPv4 `/32`. This can differ from the external address in your kubeconfig. Don't use the virtual Service IP.

Inspect the Service backend addresses:

```bash
kubectl -n default get endpointslice \
  -l kubernetes.io/service-name=kubernetes -o yaml
```

Have the administrator confirm which address applies to the data plane of your cluster.

If your cluster exposes that backend only through a legacy Endpoints object, inspect with the following command:

```bash
kubectl -n default get endpoints kubernetes -o yaml
```
The renderer accepts one verified backend address for this recorded network arrangement. A cluster requiring several API backend addresses needs a reviewed manifest change before deployment. The manifest renderer checks this distinction to avoid opening its API rule to a whole network.

To populate the verified virtual machine (VM) labels and node statistics of the dashboard, capture only the Learning Path nodes. This capture is optional and requires administrator approval for node-stat access:

```bash
kubectl get nodes \
  -l 'studio.axion.dev/pool in (n4a-regular,c4a-sandbox,n4a-sandbox)' \
  -o json > nodes.local.json
python - <<'PYNODES'
import json
from pathlib import Path
nodes = json.loads(Path("nodes.local.json").read_text())["items"]
if not 1 <= len(nodes) <= 8:
    raise SystemExit("Expected one to eight explicitly selected Learning Path nodes")
addresses = {}
for node in nodes:
    name = node["metadata"]["name"]
    labels = node["metadata"].get("labels", {})
    ips = [a["address"] for a in node["status"]["addresses"]
           if a["type"] == "InternalIP" and ":" not in a["address"]]
    if labels.get("kubernetes.io/arch") != "arm64" or len(ips) != 1:
        raise SystemExit(f"Review architecture and primary IPv4 for {name}")
    addresses[name] = ips[0]
    print(name, labels.get("node.kubernetes.io/instance-type"), ips[0])
Path("node-addresses.local.json").write_text(json.dumps(addresses, indent=2) + "\n")
PYNODES
```

This creates local configuration data. Review the names, machine types, and internal addresses before using it.

The renderer confines node-stat requests to this explicit mapping and your declared node subnet ranges. An administrator needs to approve the generated ClusterRole and ClusterRoleBinding. These grant `get` on `nodes` and `nodes/stats` for these node names. The node-stat response can include other Pods on the approved node. The application filters its own workloads, but that namespace filtering isn't enforced by the `nodes/stats` RBAC permission.

Node addresses can change after node replacement. Regenerate and re-review the mapping. Don't publish this local file.

If your administrator declines node-stat access, skip the node-address collection. Omit the entire `--node-addresses node-addresses.local.json` line from the configuration command. This configuration leaves some worker metrics and verified VM details unavailable in the dashboard. Use `kubectl` to verify placement and record unavailable metrics as missing.

Set the following environment variables, replacing the four `your-` placeholders with your verified endpoint and network ranges:

```bash
export KUBE_API_CIDR="your-control-plane-ip/32"
export NODE_CIDR="your-node-subnet-cidr"
export POD_CIDR="your-pod-range-cidr"
export SERVICE_CIDR="your-service-range-cidr"
export GEMINI_MODEL="gemini-3.8-flash"
```
Keep the recorded `GEMINI_MODEL` value and check [Gemini model availability](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/gemini/3-8-flash) for your project before deploying. 

Run the configuration script:

```bash
python tools/configure.py \
  --project "$PROJECT_ID" --location "$GOOGLE_CLOUD_LOCATION" \
  --registry "$REGISTRY" --tag "$TAG" \
  --kube-api-cidr "$KUBE_API_CIDR" --node-cidr "$NODE_CIDR" \
  --pod-cidr "$POD_CIDR" --service-cidr "$SERVICE_CIDR" \
  --node-addresses node-addresses.local.json \
  --gemini-model "$GEMINI_MODEL" --output config.local.json
```

Pin the three application images to the digests that are written by Buildx, then render the manifests. Run the following script from the same source directory, where `.build/*.json` contains the successful build metadata:

```bash
python - <<'PYCONFIG'
import json, os, re
from pathlib import Path
path = Path("config.local.json")
config = json.loads(path.read_text())
for name in ("worker", "studio", "model"):
    metadata = json.loads(Path(f".build/{name}.json").read_text())
    digest = metadata["containerimage.digest"]
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise SystemExit(f"Invalid image digest for {name}")
    config[f"{name}_image"] = f"{os.environ['REGISTRY']}/{name}@{digest}"
path.write_text(json.dumps(config, indent=2) + "\n")
PYCONFIG
python infra/render.py --config config.local.json --require-digests \
  --phase full --output generated/full.json
```

The configuration selects C4A for all three engineer workers, N4A for the manager, and N4A for validation. 

Each engineer Pod requests 4.25 CPUs, 8.5 GiB of memory, and 7 GiB of ephemeral storage across its worker and model containers. Its combined CPU and memory limits are 6.5 CPUs and 13 GiB. 

Kubernetes schedules using requests. The three Pods need 12.75 CPUs, 25.5 GiB of memory, and 21 GiB of ephemeral storage on the shared C4A node. Allow additional node disk space for container images and system overhead. Their 19.5 total CPU limit permits bursts but doesn't create more than the capacity of the shared node.

## What you've accomplished and what's next

You've selected the recorded model settings and built and pinned your own arm64 images. You've generated manifests by using your cluster network. 

Next, you'll check those manifests against the live API before deployment.
