---
title: Prepare your environment
description: Check the cluster API, Arm node pools, permissions, and source repository before deploying the workflow.
weight: 3
layout: learningpathall
---

## Confirm the cluster contract

Allow approximately two hours for the exercises, plus time for cluster provisioning and large image downloads.

Use a dedicated learning environment. Running VM nodes, disks, Artifact Registry storage, and hosted Gemini requests can incur charges even when the dashboard is idle. Namespace CPU quotas do not cap your cloud bill.

The supplied manifests target the GKE Agent Sandbox API `agents.x-k8s.io/v1beta1`, with `spec.operatingMode` and `spec.podTemplate`. The validated deployment uses GKE `1.36.4-gke.2377003`, Container-Optimized OS on `arm64`, and containerd `2.2.7`.

The [Agent Sandbox v1.0.9 resource definition](https://github.com/kubernetes-sigs/agent-sandbox/blob/v1.0.9/k8s/crds/agents.x-k8s.io_sandboxes.yaml) includes these fields. Follow [Google's Agent Sandbox installation guidance](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/how-install-agent-sandbox) for your cluster, then verify its installed custom resource definition (CRD) and use server-side dry-run later. Matching field names do not establish that the full workflow runs correctly on another controller release. If the required schema is absent, agree a compatible setup with the cluster administrator before continuing.

Use Bash and keep this terminal open as your deployment terminal. Replace the five values that start with `your-`. Use the region of your Artifact Registry repository for `REGION` and the region or zone of your GKE cluster for `CLUSTER_LOCATION`. Choose an unused `TAG` for your build. Keep `GOOGLE_CLOUD_LOCATION` set to `global` and `NAMESPACE` set to `axion-agent-studio`, which the companion renderer expects.

Connect to your cluster and check its context, runtime, Sandbox API, and node labels:

```bash
export PROJECT_ID="your-project-id"
export REGION="your-registry-region"
export CLUSTER_NAME="your-cluster-name"
export CLUSTER_LOCATION="your-cluster-region-or-zone"
export GOOGLE_CLOUD_LOCATION="global"
export REPOSITORY="your-existing-docker-repository"
export REGISTRY="$REGION-docker.pkg.dev/$PROJECT_ID/$REPOSITORY"
export TAG="lp-review-1"
export NAMESPACE="axion-agent-studio"

gcloud container clusters get-credentials "$CLUSTER_NAME" \
  --location "$CLUSTER_LOCATION" --project "$PROJECT_ID"
kubectl config current-context
kubectl get runtimeclass gvisor
kubectl explain sandbox.spec --api-version=agents.x-k8s.io/v1beta1
kubectl get nodes -L kubernetes.io/arch,node.kubernetes.io/instance-type,studio.axion.dev/pool
```

Confirm that the context is the intended cluster. The Sandbox schema must expose `operatingMode` and `podTemplate`, and the `gvisor` RuntimeClass must exist.

`GOOGLE_CLOUD_LOCATION` selects the Vertex AI endpoint for Gemini. Use `global` for this configuration; it is separate from the cluster location and Artifact Registry region.

To reproduce the validated deployment, use the machine types and **custom labels** in the table. These labels are distinct from the GKE node-pool names. Ask the administrator to configure labels on the node pools so replacements retain them.

| Custom `studio.axion.dev/pool` label | Validated machine type and capacity | Runtime |
| --- | --- | --- |
| `n4a-regular` | One `n4a-standard-2` node, 2 vCPUs | Regular container runtime |
| `c4a-sandbox` | One `c4a-standard-16` node, 16 vCPUs | gVisor |
| `n4a-sandbox` | One `n4a-standard-8` node, 8 vCPUs | gVisor |
| `system` | One `c4a-standard-2` node, 2 vCPUs | Regular container runtime |

All four pools in the validated deployment use `kubernetes.io/arch=arm64`. The three application pools must use Arm64 nodes, and the two Sandbox pools must also report `sandbox.gke.io/runtime=gvisor`. Keep the system workloads on separate regular capacity.

Use 100 GiB Hyperdisk Balanced boot disks for the Axion nodes in this setup. For GKE node-pool creation, these settings are `--disk-type=hyperdisk-balanced --disk-size=100`. The disk holds container images, writable layers, logs, and temporary model copies; its full capacity is not available as Pod ephemeral storage.

Verify the node's allocatable resources rather than assuming its advertised capacity is entirely available to Pods. To reproduce the shared-worker placement, use exactly one eligible C4A node. Its allocatable capacity must accommodate the workers' combined requests of 12.75 CPUs, 25.5 GiB of memory, and 21 GiB of ephemeral storage, with room for system workloads and runtime overhead. Image storage also consumes node disk space. If several nodes have the `c4a-sandbox` label, Kubernetes can place the workers on different nodes.

## Check the controller on Arm

Use Agent Sandbox v1.0.9 with this verified image index digest:

```text
registry.k8s.io/agent-sandbox/agent-sandbox-controller@sha256:ef1a1a3076afc996e711c44b388fbb7ffb7cd6858953d7e685166b299d77bd38
```

This index includes a Linux Arm64 image. Have the administrator use this controller version and digest when reproducing the checked deployment.

GKE applies an architecture taint to Arm nodes, as described in [Google's Arm workload preparation guide](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/prepare-arm-workloads-for-deployment). The Agent Sandbox v1.0.9 release Deployment has no Arm node selector or architecture-taint toleration. On an all-Arm cluster, have the administrator select `kubernetes.io/arch=arm64` and `studio.axion.dev/pool=system` for the controller, and add a toleration with key `kubernetes.io/arch`, operator `Equal`, value `arm64`, and effect `NoSchedule`. Keep the controller's `runtimeClassName` unset so it runs on the regular system pool. The application execution Pods use `gvisor`.

Check that the controller is available before building the images. These names match the v1.0.9 release; use your administrator's names if they differ:

```bash
kubectl -n agent-sandbox-system rollout status \
  deployment/agent-sandbox-controller --timeout=300s
kubectl -n agent-sandbox-system get deployment agent-sandbox-controller \
  -o jsonpath='{range .spec.template.spec.containers[*]}{.name}{" "}{.image}{"\n"}{end}'
kubectl -n agent-sandbox-system get pods \
  -l app=agent-sandbox-controller -o wide
```

The rollout must complete, the configured image must match the pinned digest, and the controller Pod must run on the intended regular system node. If it remains Pending, ask the administrator to check its node selector, tolerations, and Pod events. An installed CRD alone does not prove that the controller can manage Sandboxes.

## Check your command-line tools

Use Python 3.12 and Node.js 22 for the companion's Python and frontend checks. Confirm that the command-line tools are available before downloading the model or building images:

```bash
git --version
python3.12 --version
node --version
gcloud version
gke-gcloud-auth-plugin --version
kubectl version --client
docker buildx version
```

The Python output must report 3.12 and the Node.js output must report 22. Run the image-build commands on a workstation or build host where your organization permits Docker. Its Buildx builder must support `linux/arm64` images. The model download and staging step retain two copies of the approximately 4.6 GB GGUF file; allow additional space for Docker images and its build cache.

Python must also have a working trusted certificate store for the model download. If it reports `CERTIFICATE_VERIFY_FAILED`, repair the installation's CA configuration before continuing. On macOS, when `/etc/ssl/cert.pem` is your approved system CA bundle, `export SSL_CERT_FILE=/etc/ssl/cert.pem` selects it for this terminal. Keep certificate verification enabled; see [Python's certificate lookup configuration](https://docs.python.org/3.12/library/ssl.html#ssl.get_default_verify_paths).

## Arrange access before building

An administrator must allow creation and deletion of a dedicated Namespace, which is a cluster-scoped resource. Your deployment identity needs permission to read the cluster and create, patch, update, and delete the tutorial's namespaced resources: Sandbox objects, Deployments, Services, ServiceAccounts, Roles, RoleBindings, NetworkPolicies, and a ResourceQuota.

The inspection steps also require reading Nodes, RuntimeClasses, the Sandbox CRD, controller and application Deployments, Pods, events, and the Kubernetes Service's EndpointSlices or Endpoints. Readiness waits require `watch` access to Deployments, Sandboxes, and Pods. Reading Pod logs requires `get` on `pods/log`; dashboard access requires `create` on `pods/portforward`. If you run the companion README's optional checkpoint, arrange `create` on `pods/exec` for the manager as well. Have the administrator confirm these permissions before deployment.

For dashboard node details, an administrator also needs to apply the generated cluster-scoped observer role and binding. These permissions are limited to the named tutorial nodes.

Your image builder needs Artifact Registry write access. The node service account needs read access to the image repository and the GKE node permissions required by your organization.

The manager uses Workload Identity Federation for GKE to call Vertex AI without a downloaded service-account key. The cluster and regular node pool must have it enabled. Ask an IAM administrator to grant the manager's Kubernetes service account the appropriate model access. The recorded setup uses `roles/aiplatform.user` with this principal shape:

```text
principal://iam.googleapis.com/projects/PROJECT_NUMBER/locations/global/workloadIdentityPools/PROJECT_ID.svc.id.goog/subject/ns/axion-agent-studio/sa/studio-manager
```

Use your numeric Google Cloud project number for `PROJECT_NUMBER` and the project ID you exported earlier for `PROJECT_ID`. The workers and validator do not need this hosted-model permission. Follow [Google's workload authentication guide](https://docs.cloud.google.com/kubernetes-engine/docs/how-to/workload-identity) for the IAM configuration. Confirm that the Vertex AI and IAM Credentials APIs and the selected Gemini model are available to your project.

The manifests assume enforced NetworkPolicy and the GKE Dataplane V2 metadata route. They permit the trusted manager to reach its worker services, the validator, DNS, the verified Kubernetes API endpoint, the metadata endpoint, and public HTTPS. The HTTPS rule is not a hostname allowlist. The sandbox workloads do not receive general internet egress or an automatically mounted Kubernetes token.

## Clone the companion source

Clone the [Axion Agent Studio repository](https://github.com/ranimandepudi/axion-agent-studio) and select the [tested source commit](https://github.com/ranimandepudi/axion-agent-studio/tree/65b24eda61d6d6c1e04ef78cd2c46bc7a0609b32). The repository includes BSD-3-Clause-Clear sample code, CC BY-SA 4.0 documentation, and separate dependency/model notices. It excludes model weights, credentials, private deployment configuration, and recorded runs.

Use a new directory for this checkout. If the destination already exists, choose a different `LP_WORKDIR` before running the commands:

```bash
export LP_WORKDIR="$HOME/axion-lp-review-2026-11-09/axion-agent-studio"
export SOURCE_COMMIT="65b24eda61d6d6c1e04ef78cd2c46bc7a0609b32"
git clone https://github.com/ranimandepudi/axion-agent-studio.git "$LP_WORKDIR"
cd "$LP_WORKDIR"
git checkout --detach "$SOURCE_COMMIT"
git rev-parse HEAD
```

The final command must print the full commit in `SOURCE_COMMIT`. Keep this revision for the walkthrough. Read `LICENSE`, `LICENSE-SAMPLECODE`, `LICENSE-SUMMARY`, `NOTICE.md`, and `MODEL_SOURCES.md` in the checkout. The separate [validation record](https://github.com/ranimandepudi/axion-agent-studio/blob/e1e6395449504e869794aba23f67be7965db11ed/VALIDATION.md) describes the tested environment, application and browser results, build-host differences, and validation limits for this runtime source revision.

For later development, the repository's `main` branch supports `git pull --ff-only`. After preserving any local changes, use `git switch main` followed by `git pull --ff-only` to update it. The tutorial checkout is detached at its tested commit, so return to `main` before pulling updates.

Prepare the Python environment and run the companion's checks. Keep the same terminal and source directory for all subsequent application commands:

```bash
cd "$LP_WORKDIR"
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest tests infra/test_manifests.py -q
node --check web/app.js
node --test tests/frontend_live_console.test.cjs
```

Local tests exercise contracts, validation logic, and application behavior using controlled inputs. They do not prove live Gemini access, model quality, or GKE isolation. Review the source release license and notices before using the application.

At this point you have checked the cluster boundary and prepared the application source. Next, build the arm64 images and generate manifests for your own environment.
