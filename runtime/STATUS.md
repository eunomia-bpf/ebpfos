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
- BusyBox matching-image baseline remains 101 BPF compiled / 12 admitted of
  1,021 executed functions. The generic checked entry-root lowering admitted
  two formerly rejected source closures in paired four-vCPU KVM diagnostics:
  `set_normalized_timespec64` and `calc_wheel_index` (control 0/2, root 2/2).
  Automatic fixed-offset output selection passed both; a read-only timer
  argument left the IR unchanged. Raw: `results/r-busybox-entry-root-20261002/`.
  Both `F_GUEST_END` markers precede QEMU exit 0 (no shutdown `ioperm`).
- Next: derive entry-root extents and ownership from the component contract,
  rerun the matching-image set, then connect live stateful eventfd or pipe
  handoff. These map-root loads are diagnostic admission, not takeover;
  arena compat safety is isolation, not verification.
