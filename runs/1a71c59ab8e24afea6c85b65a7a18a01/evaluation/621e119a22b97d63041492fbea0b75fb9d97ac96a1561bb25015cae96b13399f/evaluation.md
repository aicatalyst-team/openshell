# OpenShell evaluation for Red Hat AI 2026

OpenShell is adjacent to OpenShift AI. It gives application teams a separate place to run agent tasks, and gives platform teams a gateway for managing those workspaces. This is a potential complement to agent development and orchestration, not a replacement for model serving or orchestration.

| Criterion | Score | Rationale |
| --- | ---: | --- |
| Audience value | 17/20 | Platform and application teams need an understandable way to run disposable agent tasks. |
| Strategic alignment | 17/20 | Agentic AI is the primary fit; Management, Observability & Security is relevant to sandbox lifecycle. |
| Strategy fit | 16/20 | The runtime addresses a problem distinct from orchestration, inference, and MCP connectivity. |
| Platform leverage | 15/20 | The Kubernetes driver and Helm chart provide a path to use platform scheduling and storage. Compatibility with restricted OpenShift workloads is unverified. |
| Demo potential | 16/20 | A team can see a workspace start, a task produce a result, and the workspace get removed. The demonstration depends on successful live validation. |
| Total | 81/100 | Pre-test assessment. |

Capability labels: `agent-runtime`, `developer-experience`, `lifecycle-management`.

The strongest demo would show teams starting a disposable workspace, running a limited non-root task, and retiring the workspace when work is done. Do not treat a successful lifecycle demo as proof of policy enforcement, filesystem isolation, or production security. The multi-component build, platform permissions, restricted workload settings, and storage placement are adoption constraints to verify.
