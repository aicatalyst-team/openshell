# NVIDIA OpenShell on OpenShift: PoC report

## Decision

OpenShell passed all four checks in the final execution on this OpenShift installation. A client using mutual TLS (mTLS) could start a disposable workspace, run a non-root task, read its output and retire the workspace. Earlier executions did not all pass and remain in the record. Proceed to a controlled pilot, not production onboarding.

Source: [NVIDIA/OpenShell](https://github.com/NVIDIA/OpenShell) at `b5fb5d59dc52281760a2020e07d075256890ced9`. Run ID: `1a71c59ab8e24afea6c85b65a7a18a01`. Strategy evaluation: 81/100, adjacent to the OpenShift AI strategy. This PoC exercised runtime infrastructure, not an agent, model server or inference provider.

## Deployment

| Component | Role in the PoC |
| --- | --- |
| Gateway | OpenShell control plane with native mTLS for the CLI |
| Supervisor | Runtime management component deployed by the Helm chart |
| Sandbox | Separate workload in which the sample process ran |
| CLI | Matching source-built client used for validation and recording |

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'primaryColor': '#EE0000', 'primaryTextColor': '#fff', 'primaryBorderColor': '#A30000', 'lineColor': '#6A6E73', 'secondaryColor': '#F0F0F0', 'tertiaryColor': '#0066CC'}}}%%
graph LR
    CLI[Matching OpenShell CLI] -->|mTLS| GW[Gateway]
    GW -->|Kubernetes driver| SB[Sandbox pod]
    GW --> PVC[Gateway data PVC]
```

Helm revision 2 of `openshell` ran in `poc-openshell-e2e-20261209` with unauthenticated access disabled (`allowUnauthenticatedUsers: false`) and the upstream OpenShift SCC values. The gateway and observed sandbox pod used the designated worker, `ocp-gb-xz56l-worker-3-cpu-f88sc`. The gateway data PVC was bound using `ibmc-vpc-block-10iops-tier`; the supervisor PDB was present. Placement and PDB checks do not establish storage recovery or high availability.

The operator supplied the gateway service account, bounded cluster permissions for its API needs, a namespaced validation Role and an authenticated run registry with an existing push/pull secret. Helm did not create the gateway service account or cluster-scoped RBAC. Pull-secret links covered `default`, `openshell`, `openshell-sandbox` and `openshell-certgen`. No privileged or `anyuid` SCC was granted. Binary OpenShift BuildConfigs built four UBI images and pushed them to `registry-autopoc-e2e-20261209.apps.ocp-gb.ibm.redhataicatalyst.com` because Quay push credentials were invalid and the internal registry backend denied access. Deployment references were pinned by digest.

| Build | Pushed image digest |
| --- | --- |
| Gateway, with vendored prover | `sha256:de737727290dceea31aa8f94c6a71a4ee3d1a02714ed2d614dfb0d3f93ea6d4c` |
| Supervisor | `sha256:37fc4eac489f8543dc5cd59aca3cd91157ddd0aa343c8641f1504bf7aaf21349` |
| Sandbox | `sha256:5ec28a1fe2a3409eeb202791ef6a2b47b057da507b46e4f8b062f34374557194` |
| CLI | `sha256:78cf14dec4df571c95d53975b0cb8164f0d25e2ee62edf6278e1eb74fd7b506e` |

## Original validation

| Check | First execution | Second execution | Final execution | Final observation |
| --- | --- | --- | --- | --- |
| Gateway readiness | Fail | Pass | Pass | HTTP 200 from `/readyz` on the health listener, distinct from the authenticated gRPC listener |
| Workspace creation | Error | Fail | Pass | Authenticated creation followed by pod Ready on the designated node with `restricted-v2` |
| Workspace task | Skip | Skip | Pass | Process UID `1001200000`; an independent command read back the exact disposable marker |
| Workspace removal | Fail | Pass | Pass | Authenticated deletion; the sandbox resource and backing pod disappeared |

Final execution `a8261eb9e5354fd997ec2156b3d963ab` completed with exit code 0: **4 pass, 0 fail, 0 error, 0 skip, 0 incomplete**. The first execution (`1bcc1a15c34045b4a96875c2aca04ee1`) used the wrong port for readiness, supplied a sandbox name longer than the API limit, and attempted to remove a sandbox that had not been created. The second (`34522c3877b84cbab6c69fc7bb526b36`) observed the requested node and SCC but checked pod readiness too early. The final script waited for Ready before checking the task. No execution was replayed for this report.

## Pipeline and follow-up

| Phase | Outcome |
| --- | --- |
| 1. Intake | Verified the pinned source and identified the gateway, supervisor, sandbox and CLI. |
| 2. Evaluate | Scored 81/100 and classified the project as adjacent. |
| 3. Fork | Synchronized the `autopoc` work branch and protected `main`. |
| 4. Plan | Defined four checks and explicit coverage exclusions. |
| 5. Containerize | Wrote UBI Dockerfiles for the four build targets. |
| 6. Build | All four builds passed on their first attempt using the run registry. |
| 7. Deploy | Prepared digest-pinned Helm values and pull-secret configuration. |
| 8. Apply | One deploy retry: Helm wait lacked ReplicaSet list permission. Direct rollout checks confirmed the retry without broadening RBAC. |
| 9. Execute | Final capture passed all four checks; earlier results retained. |
| 10. Report | Compiled this report from the original run record. |
| 11. Blog | Separate follow-up; this report does not attest to publication. |

The separate 57.2-second live recording illustrates workspace startup, a non-root sample task with result readback, and workspace retirement. It is not a substitute for the original test captures.

Before expanding the pilot, define monitoring and recovery expectations and review the operator prerequisites and registry path. Network-policy enforcement, filesystem isolation, production security, high availability, load, OIDC, GPU, inference integration and portability to other Kubernetes installations were not tested. This deployment remains in place for operator inspection.

## Run artifacts

- [Evaluation](https://github.com/aicatalyst-team/openshell/tree/954e4f196a5780f4a1b617552303c910d6f29cd7/runs/1a71c59ab8e24afea6c85b65a7a18a01/evaluation/621e119a22b97d63041492fbea0b75fb9d97ac96a1561bb25015cae96b13399f)
- [Plan](https://github.com/aicatalyst-team/openshell/tree/7229acaa3ebd130486bae1a85d275aa2e77adfb7/runs/1a71c59ab8e24afea6c85b65a7a18a01/plan/d7f249dddfd8b106319b62eb8c3738ecc733ec779eea4ee506976186a3bfb43a)
- [Test artifacts](https://github.com/aicatalyst-team/openshell/tree/9f9adb840795c372273b6b358b995406eff8b07d/runs/1a71c59ab8e24afea6c85b65a7a18a01/tests/4e038f9fe324d46d5e0d69e6c7c6842c57591d9b983f62fb052d2d646bc42f0e)

<!-- autopoc-feature-demo:start -->
## Live use-case recording

[OpenShell workspaces on OpenShift](https://drive.google.com/file/d/1QLvY8zWzuZgr0AmgwFz0OzxC5oVMpt6w/view)

Major use cases shown live on OpenShift:

- Start a workspace on demand: OpenShift runs the task workspace as a separate workload. (agent-runtime; Platform leverage)
- Run a task and verify its result: Teams can run a task without admin rights and read its result back. (developer-experience; Audience value)
- Retire the workspace when work is done: Teams can remove the temporary workspace after checking the work. (lifecycle-management; Strategy fit)

[Watch the narrated version with captions](https://drive.google.com/file/d/1gFAclxXZmUzLz8WT6aih1QKOzwZYK5RE/view)
<!-- autopoc-feature-demo:end -->


<!-- autopoc-executive:start -->
### Executive presentation and video

Generation status: **complete**.
- [Editable Slidev source](https://drive.google.com/file/d/1c4JKCCC2Ov8omGwNIdlNq5ton-CfbLfM/view)
- [Browser presentation ZIP (download and serve locally)](https://drive.google.com/file/d/1Y68QmQTGj60XKErLM2Fx_ckvb7xXviPr/view)
- [Executive PDF](https://drive.google.com/file/d/1vhlIMAZsqqTS-ol9iTkFCQlTMeNCeAI1/view)
- [Narrated executive video](https://drive.google.com/file/d/1AwWTfXVxyxsQfVLsPtkw6TL6mP_Awqz6/view)
- [Narrated use-case video](https://drive.google.com/file/d/1gFAclxXZmUzLz8WT6aih1QKOzwZYK5RE/view)
- [Executive summary](https://drive.google.com/file/d/1peTarBvG0JbwmXqzJi3D8JOiq-o17f94/view)
- [Artifact manifest](https://drive.google.com/file/d/1762TLI_myRwdHPBB_5umZkrhAOsLwgZ8/view)

<!-- autopoc-executive:end -->
