## Test the OpenShell workspace lifecycle on OpenShift

*A source-built client started a disposable workspace, verified a non-root task result, and removed the workspace.*

Could we give a sample agent task a temporary workspace on OpenShift, verify its output, and remove the workspace without giving the sample process root privileges? We tried it with OpenShell. The final execution passed all 4 checks. The earlier executions exposed an important distinction: a healthy gateway isn't evidence that a new workspace can run a task. To plan your own evaluation, [start with the checks below](#check-the-workspace-not-just-the-gateway).

## What OpenShell does

OpenShell provides a runtime for agent workspaces. A client asks the gateway to create a sandbox, then runs a command there. In this deployment, the Kubernetes driver backed the workspace with a pod. We treated the gateway, supervisor, sandbox, and command-line interface (CLI) as distinct build targets.

For teams that develop agents alongside [Red Hat OpenShift AI](https://www.redhat.com/en/technologies/cloud-computing/openshift/openshift-ai) or Open Data Hub, this is a question about where work runs, not where models run. We didn't connect a model, run an agent, or test inference integration. We used a sample command with a predictable result to check each stage separately.

The client connects to the gateway over mutual Transport Layer Security (mTLS). The gateway uses its Kubernetes driver to manage the workspace pod and has a separate data volume.

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#EE0000', 'primaryTextColor': '#fff', 'primaryBorderColor': '#A30000', 'lineColor': '#6A6E73', 'secondaryColor': '#F0F0F0', 'tertiaryColor': '#0066CC'}}}%%
graph LR
    CLI[Source-built client] -->|Mutual TLS| GW[OpenShell gateway]
    GW -->|Manages through Kubernetes driver| WS[Workspace pod]
    GW -->|Has persistent storage| PVC[Gateway data volume]
```

## Build matching components

We pinned the source to `b5fb5d59dc52281760a2020e07d075256890ced9` and built the gateway, supervisor, sandbox, and CLI from that revision. The gateway build included the vendored prover. We used Red Hat Universal Base Image containers and OpenShift binary builds. We did not substitute a prebuilt runtime image or install a separate gateway for the demo.

The registry path mattered. Quay push credentials were invalid for the run, and the cluster registry couldn't access its storage backend. The cluster operator supplied an authenticated registry and linked an existing secret to the service accounts that pushed or pulled the images. We recorded each pushed digest and used digest references for deployment. A tag made the build easy to find, but the digest identified the bytes the deployment used.

## Deploy with scoped access

We deployed the upstream Helm chart with run-specific values. The cluster operator provided the gateway service account, scoped application programming interface (API) permissions, and a namespaced validation role. We disabled chart creation of the gateway service account and cluster-scoped role bindings. The gateway required authentication, and the observed sandbox pod used the `restricted-v2` security context constraint. We left the supervisor pod disruption budget enabled and didn't grant a privileged or `anyuid` constraint.

We set gateway placement in the chart and selected the same worker when requesting the sandbox. The gateway data claim used `ibmc-vpc-block-10iops-tier`. We verified placement on the designated worker and confirmed that the gateway data claim bound. These checks describe the setup for this run; they don't establish storage recovery or high availability.

Helm's wait step lacked permission to list ReplicaSets. Instead of expanding access, we used direct namespaced rollout checks on a bounded retry. Record that distinction if you reproduce the approach: Helm created resources, but its wait step couldn't read everything it expected to inspect.

## Check the workspace, not just the gateway

We kept 4 checks separate to make failures easier to diagnose. Use this inventory to plan a repeatable pilot, and [review the captured run report](https://github.com/aicatalyst-team/openshell/blob/b69fc5e3cdf9bcbf66626aa735e34c6f7b6462b0/runs/1a71c59ab8e24afea6c85b65a7a18a01/report/70dfccb4d7b4e258cab021f2d9956b8b0fda2f74c803c1140a341b6e9bfcd692/poc-report.md) for the recorded details.

| Check | First | Second | Final | What we observed in the final execution |
| --- | --- | --- | --- | --- |
| Gateway readiness | Fail | Pass | Pass | The health listener returned status 200 (OK) from `/readyz`. It was separate from the authenticated client listener. |
| Workspace creation | Error | Fail | Pass | The authenticated request created a workspace. Its backing pod became ready on the designated worker. |
| Sample task | Skip | Skip | Pass | The process returned a nonzero user ID. A separate command read back the exact marker that the task wrote. |
| Workspace removal | Fail | Pass | Pass | The authenticated delete removed the sandbox resource and its backing pod. |

In the first execution, we sent the readiness request to the wrong listener and supplied a sandbox name longer than the pinned API allowed. We skipped the task, and removal failed because there was no workspace to remove. In the second execution, we saw the pod on the right worker but checked readiness too soon. We skipped the task again. In the final execution, we used the right health listener, a shorter name, and a bounded wait for pod readiness. We kept all 3 executions in the run record rather than treating the final 4 passes as the entire history.

The nonzero user ID establishes that the sample process wasn't root. It does not tell us every permission that process had, whether filesystem isolation held, or what work the cluster administrator must do. Likewise, the presence of a network policy or a failed connection would not, by itself, show that the policy caused the failure. We didn't test network enforcement in this run.

## Try a controlled pilot

1. Agree with the cluster operator on a dedicated namespace, an approved registry, scoped access, placement, and storage. Consult the [Red Hat OpenShift Container Platform documentation](https://docs.redhat.com/en/documentation/openshift_container_platform/) for the build and access model on your cluster.
2. Build the client and runtime from the same pinned source, deploy by digest, and check the health listener.
3. Request a disposable workspace and wait for its pod to become ready before starting the sample task. Give the wait a time limit. Read the expected result back in a separate command.
4. Remove only the workspace your check created. Confirm both the resource and pod disappear. Keep the outcomes of every execution, including skips and errors.

Start with a narrow question and a deterministic task. Before you expand the pilot, decide how you'll monitor the gateway and what a successful recovery looks like. Validate the security controls you need with reachable controls and explicit assertions. This run didn't cover production security, reliability under load, high availability, OpenID Connect, graphics processing units (GPUs), or portability to other Kubernetes installations. To run a similarly scoped pilot, [use the published test plan as a starting point](https://github.com/aicatalyst-team/openshell/blob/7229acaa3ebd130486bae1a85d275aa2e77adfb7/runs/1a71c59ab8e24afea6c85b65a7a18a01/plan/d7f249dddfd8b106319b62eb8c3738ecc733ec779eea4ee506976186a3bfb43a/poc-plan.md).
