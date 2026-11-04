# The selected QEMU binary lacked the network backend

A VM runner can find QEMU on PATH and still fail before boot because that build lacks the networking mode requested by the command. Replacing that executable can clear startup while leaving guest readiness and workload completion unresolved; those outcomes need separate evidence. The [July 1 retry](https://github.com/eunomia-bpf/ebpfos/blob/762741ec8a2316bf08102d941c3dc2fbc795dded/docs/tmp/2026-07-01-yolofs-e2e-vm-retry.md) records exactly that sequence.

## What happened

On 2026-07-01, the upstream `make test-e2e-vm` target under `timeout 900` returned status 2. Its default PATH resolved QEMU to `/usr/local/bin/qemu-system-x86_64`, whose startup error was `network backend 'user' is not compiled into this binary`. This was before the mounted filesystem test body. Putting `/usr/bin:/bin` first allowed system QEMU to start an Ubuntu 24.04 guest: the report records completed cloud-init, a login prompt and a listening `ssh.socket`. The Make target still returned 2 after the runner's 120-second readiness wait; manual SSH probes reset. It never reached guest module installation, reload or Rust tests. The two status-2 outcomes therefore identify different failed stages, not the same QEMU failure. Evidence and raw paths: [July 1 report](https://github.com/eunomia-bpf/ebpfos/blob/762741ec8a2316bf08102d941c3dc2fbc795dded/docs/tmp/2026-07-01-yolofs-e2e-vm-retry.md), `results/reproduction/2026-07-01-official-workloads/yolofs-e2e-vm-retry/{yolofs-test-e2e-vm-retry.log,yolofs-test-e2e-vm-retry-system-qemu.log,yolofs-vm-system-qemu-boot.log}`. The report also records stopping that guest and finding no remaining launcher/test processes.

The [July 2 follow-up](https://github.com/eunomia-bpf/ebpfos/blob/762741ec8a2316bf08102d941c3dc2fbc795dded/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) retained the system-QEMU PATH and used the public compat branch, revision f37d1758. It first passed SSH/9p readiness but lacked guest `make`; after dependency installation, generated `yolofs.mod.c` polluted a source wildcard. Only after both repairs did the reported guest kernel 6.8.0-124-generic build/load/test/unload complete with 593 passed and zero failed, target status 0. Raw: `results/reproduction/2026-07-02-official-workloads/yolofs-compat-e2e-vm/`, especially `make-test-e2e-vm-clean-kmod.log`. This is a different branch and prepared environment. It does not show that selecting system QEMU alone fixed the earlier main-checkout readiness failure. The complete documents were committed together in [762741ec](https://github.com/eunomia-bpf/ebpfos/commit/762741ec); their later d8a39e53 versions have identical Git blobs. The unrelated workload scope stays in the [workload summary](historical-workload-oracles.md).

## Root cause

The startup error directly identifies a missing user-network build capability in the first executable. Inference: checking that a command exists, or relying on its common basename, cannot establish the optional features of the selected binary. The [retry report](https://github.com/eunomia-bpf/ebpfos/blob/762741ec8a2316bf08102d941c3dc2fbc795dded/docs/tmp/2026-07-01-yolofs-e2e-vm-retry.md) does not establish the cause of the subsequent SSH/9p readiness failure; a running guest and listening socket alone did not satisfy the runner's full readiness condition. No emulator-version defect or kernel/BPF failure is inferred from either target exit code.

## Options and trade-offs

- Select the installed compatible executable through the runner's existing command input or PATH. This was the recorded cheap repair and retained the requested user-network setup. A usable guest still requires its separate readiness and workload outcomes; the cited [two reports](https://github.com/eunomia-bpf/ebpfos/blob/762741ec8a2316bf08102d941c3dc2fbc795dded/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) show the remaining preparation work.
- Build QEMU with the required backend. This keeps the intended guest/network interface but costs build time and disk, with no measured benefit here. This is an available option, not a reported attempt.
- Change the network arrangement, or omit networking for a closure test that needs none. That can remove the missing-feature dependency, but a workload that uses SSH or network services needs equivalent access and readiness; changing to tap networking also changes host setup effort. This is an alternative design choice, not evidence that the historical upstream target ran that way.

These orchestration choices neither lower Linux source nor alter what the stock BPF verifier accepts. No startup failure supplies a performance sample, and the successful external module suite is no admission result for the compiled eBPF kernel. Today's [design P4 and Measurement](../../docs/design.md) uses native Linux separately as the differential oracle and requires actual compiled closure tests in KVM; the same distinction between launcher, guest and tested code applies. The July [story document](https://github.com/eunomia-bpf/ebpfos/blob/762741ec8a2316bf08102d941c3dc2fbc795dded/docs/idea-story.md) then owned a narrower VFS-policy claim, which remains history.

## Decision and rule location

The historical backend mismatch was bypassed with system QEMU; main-checkout readiness remains unresolved in the cited retry, while the later compat suite reports success after additional repairs. [AGENTS.md Execution evidence](../../AGENTS.md) owns real execution claims and raw failures; [design Measurement](../../docs/design.md) owns matched compiled/native execution. No new prerequisite registry or product admission gate follows from this launcher failure.

## Notice it early

Keep the resolved executable, requested backend and first actual startup error with the failed attempt. When retrying, distinguish QEMU startup, guest boot, SSH/share readiness, build and workload exit. A timeout or Make status alone cannot locate the fault, as the [July 1 report](https://github.com/eunomia-bpf/ebpfos/blob/762741ec8a2316bf08102d941c3dc2fbc795dded/docs/tmp/2026-07-01-yolofs-e2e-vm-retry.md) demonstrates. The historical reports were reread here; no original raw log was independently recovered and no VM or performance test was rerun.

## Related lessons

[PTY launch stops](pty-background-guest-launch.md), [guest launch diagnostics](silent-guest-launch-preconditions.md), [workload reproduction limits](historical-workload-oracles.md).
