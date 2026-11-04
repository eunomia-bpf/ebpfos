# A booted guest was not ready to run the workload

Cloud-init completion and a login prompt do not establish that the host can execute commands or access the shared filesystem inside a guest.

## What happened

The [July 1 VM retry](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-yolofs-e2e-vm-retry.md) booted Ubuntu 24.04 and saw `ssh.socket` listening, but its SSH/9p readiness wait expired after 120 seconds; manual SSH returned `Connection reset by peer`. Module installation, reload and Rust tests never ran. Raw: `results/reproduction/2026-07-01-official-workloads/yolofs-e2e-vm-retry/yolofs-vm-system-qemu-boot.log`. The [July 2 compat reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) later passed readiness and completed 593 compat-branch tests; it does not identify the root cause of the earlier main-checkout readiness failure.

## Root cause

The observed boundary was host-to-guest command/share access, rather than boot. The exact earlier connection-reset cause remains undiagnosed; attributing it to kernel-module code would be an inference unsupported by this report.

## Options and trade-offs

Probe the actual command and shared-input path needed by the workload. Increasing a timeout can accommodate a slow boot but cannot repair persistent access failure. Serial execution can diagnose the guest at additional effort and changes the runner path. These infrastructure choices preserve Linux behavior only once the same workload really runs; they provide no verifier or performance credit by themselves.

## Decision and rule location

The later compat workload ran; the earlier connection-reset diagnosis remains open historically. [AGENTS.md Execution evidence](../../AGENTS.md) owns the execution boundary and [design Measurement](../../docs/design.md) owns the oracle.

## Notice it early

Locate the first workload command in the log. Preserve readiness errors and guest serial output separately; a login prompt or listening socket alone is insufficient.
