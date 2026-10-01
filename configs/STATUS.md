# Lane K status

- Kernel branch `ebpfos/v7.1.8` pushed at `94afd875d` and parent gitlink updated with `configs/KERNEL-DELTA.md`.
- Works: keyless x86_64 kernel build; four-vCPU KVM component call, two-role package dispatch, and provider frame probe.
- Raw evidence: `results/K-2026-10-01/build-94afd.log`, `component-call-94afd.log`, `component-dispatch-94afd.log`, `provider-94afd/`.
- Removed: verifier detours, placed JIT/continuations, machine-root KOperations, signatures and certificate requirement.
- Legacy closure `run-kvm.sh package` still imports deleted successor runtime before boot; dispatch KVM is the current package/epoch oracle.
- Next: lanes R/E3 rebuild on `94afd875d`; coordinator can remove or rewrite the obsolete closure runner.
