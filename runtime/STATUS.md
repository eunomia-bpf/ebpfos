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
- Matching-image BusyBox full set: 101/1,021 BPF compiled, 14/1,021 passed
  the stock verifier, up from 101/12. The opt-in checked 16-byte output root
  admitted `calc_wheel_index` and `set_normalized_timespec64` in two real
  four-vCPU KVM batches; 897 unmapped-x86 first failures remain. Raw:
  `results/r-busybox-root-main-20261002/current/`; report:
  `runtime/checked-output-root-main.md`. The paired 51-case audit remains at
  `results/r-busybox-entry-root-cohort-20261002/`.
- Next: derive output-root extents and ownership from the component contract
  before live takeover. Synthetic-entry admission is not execution or Linux
  object identity; arena compat safety is isolation, not verification.
