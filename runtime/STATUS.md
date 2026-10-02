# Lane R status

- The L1 API in `runtime/include/ebpfos_runtime.h` registers stable handles,
  admits 1..N-program packages, drains calls, transfers opaque state with a
  schema hash, publishes an epoch, and aborts failed migration. `ebpfosctl`
  controls the root. `replace_at` / `publish-at` accept any increasing epoch.
- Live calls use kernel per-handle epoch leases and immutable role bundles;
  the userspace registry is a control mirror. Admission leases referenced
  state maps. The pinned kernel's stock verifier checks providers.
- `make kvm-test` passed 10/10 on real 4-vCPU KVM, kernel `29dd1b55b`,
  Ubuntu clang 18.1.3. Raw: `results/kvm-test-20261002T204038Z/`.
- The stateful toy oracle uses `ebpfos_runtime_replace` with real kernel
  admission, gate and publish ioctls. Two continuous loops completed 3,468
  and 3,297 calls through V1 to V2. V3 import faulted, both abort hooks ran,
  V2 remained live, and final counters matched with zero mixed or lost calls.
  Raw: `results/kvm-test-20261002T204038Z/component-replace/console.log`.
- The two-role API guest injected failure on its second admission after the
  first sealed. `abort_candidate` closed that grant; epoch stayed 0 and the
  caller saw `ENOENT`. Fresh providers then sealed and published both roles
  together at epoch 7. The first retry on the original program FD failed
  `EALREADY` (errno 114), so a new load is required after an aborted seal; raw:
  `results/r-two-role-partial-admission-20261002/console.log`.
  Passing raw: `results/kvm-test-20261002T204038Z/component-two-role-runtime/console.log`.
- The CLI two-role guest separately checks `publish-at`. The control guest
  covers six candidate cleanup paths; a committed package is retained if
  resume reports an error. The IRQ stream delivered 393/393 events.
- Cleanup fallout is resolved: closure tests no longer import the deleted
  successor runtime, call variants do not require its caller emitter, and
  the provider oracle describes direct publication. Host checks pass.
- Matching-image BusyBox baseline remains 101 BPF compiled / 12 admitted of
  1,021. The generic fixed-offset output root moved 2/51 paired scalar
  invalid-access rejects to stock-verifier admission in four-vCPU KVM;
  49 remain rejected. All 51 guests reached `F_GUEST_END`. Raw:
  `results/r-busybox-entry-root-cohort-20261002/`; detailed
  limitations: `runtime/entry-root-cohort.md`. The full metric is unchanged.
- Next: derive entry-root extents and ownership from the component contract,
  rerun the matching-image set, then connect live stateful eventfd or pipe
  handoff. These map-root loads are diagnostic admission, not takeover;
  arena compat safety is isolation, not verification.
