# Lane R status

- Stable handles route to independent immutable role bundles. Native object
  boundaries use per-call kernel epoch leases, not the userspace mirror.
- Root-only direct publication atomically swaps 1..N admitted roles per handle.
  Quiesce drains old calls before migration; abort resumes the old epoch.
- Admission leases every state map actually used by a provider. The verifier
  uses the stock pinned kernel semantics; legacy policy ioctls are gone.
- The generic IRQ entry uses a per-handle try-lease and holds RCU until exit.
  A 4-vCPU KVM hrtimer saw V1, `-EAGAIN` while quiesced, V2 after publish,
  and V2 after a faulting V3 import. Its continuous run delivered all 395
  generated events after 65 gated retries, with no mixed epochs.
- Last complete `make kvm-test`: 6/6 PASS at
  `results/kvm-test-20261001T223342Z/`; build log at
  `results/r-replace-no-digest-20261001/full/make-kvm-test.log`.
- Active call package generation now emits only the typed ABI descriptor and
  initial state. Targeted call, noop and stateful replace guests passed at
  `results/r-minimal-descriptor-20261001/` on the last built KVM image.
- Current full `make kvm-test` stopped before boot: concurrently edited
  `kernel/ebpfos/koperation.c` refers to undefined
  `EBPFOS_KOP_BIT64_SET_NOLOCK`; raw build log is
  `results/r-minimal-descriptor-20261001/make-kvm-test.log`.
  The direct cached suite passed 5/6; its IRQ module load reported
  `invalid module format` with a cached image. Raw logs are in
  `results/r-minimal-descriptor-20261001/cached-suite/`.
- BTF-generated struct_ops candidates for `file_operations` and
  `net_device_ops` do not load (`ENOTSUPP`); L1 remains the recommended route.
  KVM comparison is in `runtime/structops-eval/README.md`.
- Next: rerun full `make kvm-test` when the shared kernel build compiles;
  continue removing obsolete manifest identity code outside the active path.
