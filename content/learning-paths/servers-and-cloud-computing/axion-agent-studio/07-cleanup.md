---
title: Save evidence and clean up
description: Export the review results and remove only the resources created for this Learning Path.
weight: 8
layout: learningpathall
---

## Preserve data for review

Export the run, artifacts, and metrics by using the commands in [Inspect the run evidence](/learning-paths/servers-and-cloud-computing/axion-agent-studio/05-run/#inspect-the-run-evidence) before deleting workloads. Record any manual checkout checks alongside them. Review evidence for project identifiers, endpoint addresses, account names, and private code before sharing it publicly.

The manager stores run data in an `emptyDir` volume. The validator keeps accepted candidates in process memory. The model init container copies weights into another temporary volume. A Pod replacement can lose this state. An old dashboard record doesn't guarantee that its candidate quote service is still available. Rerun the workflow if the validated candidate has disappeared.

## Remove the Learning Path workloads

Return to the terminal holding the port-forward and press **Ctrl+C**. 

In the deployment terminal, confirm the context and review the Namespace contents:

```bash
cd "$LP_WORKDIR"
kubectl config current-context
kubectl -n "$NAMESPACE" get pods,services,sandboxes.agents.x-k8s.io
```

For the dedicated installation that was created for this Learning Path, have the same authorized operator or administrator remove the manifest set. This includes its node observer ClusterRole and ClusterRoleBinding:

```bash
kubectl delete -f generated/full.json
```

This manifest includes the Namespace, so deletion removes everything inside it. Use this command only for the dedicated Learning Path installation. If there are other resources in the Namespace, coordinate cleanup before deleting the Namespace.

Deleting Pods or a Namespace doesn't stop charges for a fixed-size GKE node pool. Have the cluster owner scale down or remove dedicated Learning Path pools. Don't stop individual managed virtual machines (VMs) in Compute Engine as a substitute for changing their GKE node pool.

The cluster, shared VPC, registry, and node pools aren't deleted by the application manifests. Remove only Learning Path-specific image versions if you no longer need them.   

Keep shared registry, node, and  Identity and Access Management (IAM) configuration intact. If the manager IAM grant was created solely for this Learning Path, have its administrator remove that specific principal binding.

## What you've accomplished

You've deployed a bounded coding-agent workflow and used local Gemma inference on C4A for three roles. You've validated generated behavior on N4A and served the accepted shop through an N4A manager. You also separated VM capacity from Pod quotas and measured usage.

Keep your run evidence with the configuration and image digests that you used. Record any failed or skipped checks for future reference.
