# Lane R status

- The L1 API in `runtime/include/ebpfos_runtime.h` registers stable handles,
  admits 1..N-program packages, drains calls, transfers opaque state with a
  schema hash, publishes an epoch, and aborts failed migration. `ebpfosctl`
  controls the kernel root. `replace_at` / `publish-at` accept any strictly
  increasing epoch; the two-role KVM guest published epoch 7 from epoch 0.
- Live kernel calls use per-handle epoch leases and immutable role bundles.
  The userspace registry is only a control mirror. Admission leases all
  referenced state maps; the pinned kernel's stock verifier checks providers.
- `make kvm-test` passed 10/10 on real 4-vCPU KVM, pinned kernel `29dd1b55b`,
  Ubuntu clang 18.1.3. Raw output: `results/kvm-test-20261002T200221Z/`.
- The stateful toy replacement oracle now calls `ebpfos_runtime_replace` for
  V1, V2 and faulting V3 using real kernel admission, gate and publish ioctls.
  Its verified provider imports state after admission. Two continuous caller
  loops completed 2,241 and 3,132 calls through V1 to V2; the candidate V3
  import faulted, both abort hooks ran, V2 remained live, and final counters
  matched with zero mixed or lost calls. Raw:
  `results/kvm-test-20261002T200221Z/component-replace/console.log`.
- The two-role runtime guest sealed two independent verified entrypoints in
  one admission callback and published both at epoch 7 atomically. It routed
  role 0 and the second role through their distinct methods. The CLI guest
  still checks `publish-at` separately.
- Optional `abort_candidate` now releases a rejected package after partial
  admission or a pre-publication gate, export, import or publish failure. It
  never releases a committed package when resume reports an error. The control
  guest checked six cleanup paths, including one of two members admitted.
- The non-tail continuation, two-role publication, multi-map lease, runtime
  control, IRQ gate/rollback and native drain guests also passed. The IRQ
  stream delivered 395/395 events across its gate and epoch transition.
- Cleanup fallout is resolved: closure checks no longer import the deleted
  successor runtime, call variants do not require its caller emitter, and
  the provider oracle describes direct publication. Host closure and control
  checks pass. The non-tail variant runs in `make kvm-test`.
- Next integration: use a loadable stateful eventfd or pipe provider for live
  object handoff. The toy replacement check does not establish that result.
