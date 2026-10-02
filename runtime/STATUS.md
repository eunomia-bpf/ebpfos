# Lane R status

- The L1 API is in `runtime/include/ebpfos_runtime.h`. It registers stable
  handles and contracts, admits 1..N programs, quiesces and drains calls,
  exports/imports opaque state with a schema hash, publishes one new epoch,
  and aborts a failed migration. `cmd/ebpfosctl` controls the kernel root.
- Kernel object calls use per-handle epoch leases and immutable role bundles.
  The userspace registry is a control mirror, not the live dispatch path.
  Admission leases every referenced state map; the pinned kernel's stock
  verifier checks the BPF programs. No verifier limits were raised.
- `make kvm-test` passed 9/9 in real 4-vCPU KVM on pinned kernel
  `29dd1b55b` with Ubuntu clang 18.1.3. Raw output:
  `results/kvm-test-20261002T193551Z/`.
- The stateful toy replacement oracle kept two caller loops running through
  V1 to V2 export/import and a faulting V3 import. It recorded 4,110 and
  6,919 calls, matching final state counters, with zero mixed or lost calls;
  raw: `results/kvm-test-20261002T193551Z/component-replace/console.log`.
- The non-tail continuation, two-role publication, multi-map lease, runtime
  control, IRQ gate/rollback and native drain guests also passed. The IRQ
  stream delivered 403/403 events across its gate and epoch transition.
- Cleanup fallout is resolved: closure checks no longer import the deleted
  successor runtime, call variants no longer require its caller emitter, and the
  provider oracle documents the current direct-publish path. The non-tail
  variant now runs in `make kvm-test`. Host closure and control checks pass.
- Next integration: apply this API to a loadable live-object provider for
  stateful eventfd or pipe handoff when that package is available. The toy
  replacement check does not establish that live-object result.
