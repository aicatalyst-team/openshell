"""Record the OpenShell workspace lifecycle against this run's deployment."""

import datetime
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from uuid import uuid4

from autopoc.capture import AttemptRecorder


NAMESPACE = "poc-openshell-e2e-20261209"
NODE = "ocp-gb-xz56l-worker-3-cpu-f88sc"
CLI = "/workspace/bin/openshell"
OC = ["oc", "-n", NAMESPACE, "--request-timeout=55s"]
DRIVER_CONFIG = json.dumps({"kubernetes": {"pod": {"node_selector": {
    "kubernetes.io/hostname": NODE,
}}}})


def timestamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def command(recorder, scenario, argv, timeout, check):
    started, clock = timestamp(), time.monotonic()
    try:
        result = subprocess.run(argv, timeout=timeout, capture_output=True, text=True)
        if result.returncode != 0:
            outcome, error = "error", f"{argv[0].rsplit('/', 1)[-1]} exit {result.returncode}"
        elif check(result.stdout):
            outcome, error = "pass", None
        else:
            outcome, error = "fail", "Output did not meet the assertion"
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        outcome, error = "error", type(exc).__name__
    return recorder.record(scenario, "cli", outcome, time.monotonic() - clock,
                           started_at=started, error=error)


def readiness(recorder, url):
    pki = Path(os.environ["OPENSHELL_POC_MTLS_DIR"])
    context = ssl.create_default_context(cafile=pki / "ca.crt")
    context.load_cert_chain(pki / "tls.crt", pki / "tls.key")
    for retry in range(3):
        started, clock = timestamp(), time.monotonic()
        try:
            with urllib.request.urlopen(url.rstrip("/") + "/readyz", context=context, timeout=6) as response:
                code = response.status
                outcome = "pass" if code == 200 else "fail"
                error = None if code == 200 else f"HTTP status {code}"
        except urllib.error.HTTPError as exc:
            outcome, error = "fail", f"HTTP status {exc.code}"
        except (OSError, ValueError) as exc:
            outcome, error = "error", type(exc).__name__
        result = recorder.record("gateway-readiness", "http", outcome, time.monotonic() - clock,
                                 started_at=started, error=error)
        if outcome == "pass":
            break
        if retry < 2:
            time.sleep(2)
    return result


def main():
    recorder = AttemptRecorder.from_environment()
    results = [readiness(recorder, sys.argv[1])]
    name = f"validation-1a71c59a-{uuid4().hex[:8]}"
    pod = f"default--{name}"
    marker = "openshell-workspace-result-1a71c59a"
    observations = {"sandbox_name": name, "sandbox_pod": pod}

    def pod_check(output):
        obj = json.loads(output)
        observations["sandbox_node"] = obj["spec"]["nodeName"]
        observations["sandbox_scc"] = obj["metadata"]["annotations"].get("openshift.io/scc")
        return (obj["metadata"]["namespace"] == NAMESPACE
                and obj["metadata"]["name"] == pod
                and observations["sandbox_node"] == NODE
                and observations["sandbox_scc"] == "restricted-v2"
                and any(c["type"] == "Ready" and c["status"] == "True"
                        for c in obj["status"]["conditions"]))

    created = command(recorder, "sandbox-create", [CLI, "sandbox", "create", "--name", name,
        "--driver-config-json", DRIVER_CONFIG, "--no-create-retry", "--no-auto-providers",
        "--detach", "--", "/bin/sleep", "600"],
        135, lambda text: name in text)
    if created["status"] == "pass":
        created = command(recorder, "sandbox-create", [*OC, "get", "pod", pod, "-o", "json"],
                          25, pod_check)
    results.append(created)

    def check_uid(output):
        uid = output.strip()
        if not uid.isdecimal():
            return False
        observations["command_uid"] = int(uid)
        return int(uid) != 0

    if created["status"] == "pass":
        execute = [CLI, "sandbox", "exec", "--no-tty", "--no-login-shell", name, "--"]
        task = command(recorder, "workspace-task", [*execute, "id", "-u"], 20, check_uid)
        if task["status"] == "pass":
            task = command(recorder, "workspace-task", [*execute, "sh", "-c",
                'printf "%s\\n" "$1" > /sandbox/poc-result.txt', "sh", marker], 20, lambda _: True)
        if task["status"] == "pass":
            task = command(recorder, "workspace-task", [*execute, "cat", "/sandbox/poc-result.txt"],
                           20, lambda text: text.strip() == marker)
    else:
        task = recorder.record("workspace-task", "cli", "skip", 0,
                               error="Sandbox readiness was not established")
    results.append(task)

    # Always attempt cleanup: a timed-out CLI may already have submitted the request.
    deleted = command(recorder, "sandbox-delete", [CLI, "sandbox", "delete", name], 25,
                      lambda text: name in text and "already deleted" not in text)
    if deleted["status"] == "pass":
        deleted = command(recorder, "sandbox-delete", [*OC, "wait", "--for=delete",
            f"sandbox/{pod}", f"pod/{pod}", "--timeout=45s"], 50, lambda _: True)
    results.append(deleted)
    print(json.dumps({"results": results, "observations": observations}))
    return int(any(result["status"] != "pass" for result in results))


if __name__ == "__main__":
    sys.exit(main())
