# The booted image lacked tools needed by the guest build

A guest image that boots and accepts commands can still lack the compiler, build tool or matching headers required by an upstream workload. Host-installed tools do not fill that guest dependency.

## What happened

The July 1 [public-artifact attempt](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-yolofs-public-artifact-reproduction-update.md) reached a VM that lacked make. The July 2 [compat retry](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) again passed readiness but failed for missing make, then installed make, gcc, linux-headers-6.8.0-124-generic and libcap2-bin inside the guest. After separately fixing generated module-source pollution, the guest built/loaded the module and passed 593 tests. Raw: `results/reproduction/2026-07-02-official-workloads/yolofs-compat-e2e-vm/guest-build-deps.log` and attempt/final logs.

## Root cause

The minimal Ubuntu image lacked the upstream target’s guest build prerequisites. The report directly identifies missing make and the installed matching dependency set.

## Options and trade-offs

Preparing the existing guest preserves the upstream build location at modest package/setup cost. Shipping a prebuilt module reduces guest build work but must match the guest kernel and changes the reproduced build scope. Building on the host can diagnose source errors but cannot stand in for the guest run. Dependency installation does not alter stock BPF acceptance or prove this project’s Linux equivalence; setup time must remain distinct from workload performance.

## Decision and rule location

The historical guest dependencies were installed, and the later compat run completed. [AGENTS.md Execution evidence](../../AGENTS.md) owns real guest execution; [design Measurement](../design.md) owns build and execution scope.

## Notice it early

Check prerequisites from inside the intended guest, including its matching kernel headers. Keep readiness, build and test failures as separate stages.
