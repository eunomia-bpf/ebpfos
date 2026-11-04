# A default package cache was not writable by the experiment user

A dependency runner can fail before testing because its default user cache belongs to a different user or is not writable. This setup error supplies no workload or compiler verdict.

## What happened

The [July 1 runtime reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-agent-runtime-environment-workload-reproduction.md) records that the first OpenHands SDK `uv run` failed at the user-level wheel cache. Setting repository-local `UV_CACHE_DIR` and `UV_PROJECT_ENVIRONMENT` let the same selected workspace/editor/terminal tests run: 195 passed. Raw: `results/reproduction/2026-07-01-official-workloads/openhands-sdk-targeted-pytest.log` and `openhands-sdk-targeted-pytest-local-uv-cache.log`. The [June 30 filesystem report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) records the same cache permission obstacle when installing Mirage; a task-local cache repaired setup. These are host dependency/test diagnostics.

## Root cause

The default cache location was not writable in the recorded execution environment. The reports do not establish why its ownership or permissions differed.

## Options and trade-offs

Changing a shared home cache’s ownership affects other users and experiments. A task-owned cache isolates setup with extra disk/download cost; reusing a writable cache saves time but needs the actual package environment. Skipping tests saves effort while leaving coverage unavailable. None improves Linux fidelity, stock acceptance or product speed.

## Decision and rule location

The historical reruns used local cache/environment paths. [AGENTS.md Git workflow](../../AGENTS.md) protects the shared checkout; [AGENTS.md Execution evidence](../../AGENTS.md) owns honest scope. Host dependency installation remains orchestration, separate from today’s C++ compiler and KVM execution.

## Notice it early

Check the first failure and effective cache path before interpreting a test exit. Use task-owned writable directories and preserve the original setup error; report whether tests actually began.
