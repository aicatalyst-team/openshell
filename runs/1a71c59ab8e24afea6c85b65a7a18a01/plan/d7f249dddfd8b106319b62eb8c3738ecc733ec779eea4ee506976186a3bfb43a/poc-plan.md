# OpenShell on OpenShift PoC plan

**Objective:** Establish whether teams can create a disposable OpenShell workspace, run a limited task in it, and retire it on this OpenShift installation. OpenShell is agent-runtime infrastructure. This test does not exercise a model, an agent, or an inference provider.

Use OpenShell revision `b5fb5d59dc52281760a2020e07d075256890ced9`. Build the gateway with the vendored prover, the supervisor, the sandbox runtime, and a matching test and demo CLI from source. Build with binary BuildConfigs in `poc-openshell-e2e-20261209`, and deploy app images by digest. This run uses `registry-autopoc-e2e-20261209.apps.ocp-gb.ibm.redhataicatalyst.com` because Quay credentials are invalid and the internal registry backend denies access.

Deploy Helm release `openshell` in `poc-openshell-e2e-20261209`. Gateway and sandbox PVC consumers must run on `ocp-gb-xz56l-worker-3-cpu-f88sc` with `ibmc-vpc-block-10iops-tier`. For sandbox placement, use `template.driver_config.kubernetes.pod.node_selector` as implemented by the Kubernetes driver. The operator provided the `openshell` service account with a bounded cluster read and TokenReview grant, a namespaced validation Role, and registry secret links. Retain PDB, restricted-v2, non-root operation, and sandbox isolation. Disable Helm creation of the gateway service account and cluster-scoped RBAC. Prepare normal gateway mTLS access off-camera.

| Scenario | Acceptance condition |
| --- | --- |
| `gateway-readiness` | The deployed gateway readiness endpoint returns HTTP 200. This check does not establish authenticated or sandbox behavior. |
| `sandbox-create` | The authenticated client creates a new disposable sandbox. Its backing pod reaches Ready on the designated node, with the `restricted-v2` SCC. Check the logical and workspace-prefixed names separately. |
| `workspace-task` | A command run through OpenShell returns a numeric nonzero UID. A task writes a disposable marker in the workspace and an independent command reads it back exactly. |
| `sandbox-delete` | The authenticated client retires only the sandbox created for this run. The corresponding sandbox resource and pod disappear within the bounded wait. |

Capture each original attempt with `capture-execution` and keep result categories distinct. Follow dependent scenarios only when their prerequisites hold. No production security, filesystem isolation, network enforcement, HA, load, OIDC, GPU, or Kubernetes portability claims are in scope. After a complete all-pass capture, record the validated workflow in a separate disposable sandbox and leave the deployment in place for operator inspection.
