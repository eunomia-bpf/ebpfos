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
- The two-role KVM guest aborted a second-admission failure at epoch 0, then
  published both roles at epoch 7. An aborted seal requires a fresh program FD.
  Raw: `results/r-two-role-partial-admission-20261002/console.log` and
  `results/kvm-test-20261002T204038Z/component-two-role-runtime/console.log`.
- The CLI two-role guest separately checks `publish-at`. The control guest
  covers six candidate cleanup paths; a committed package is retained if
  resume reports an error. The IRQ stream delivered 393/393 events.
- Cleanup fallout is resolved: closure tests no longer import the deleted
  successor runtime, call variants do not require its caller emitter, and
  the provider oracle describes direct publication. Host checks pass.
- Latest same-image full KVM census: 163/1,021 BPF, 51/1,021 verifier
  admissions (`results/r-scalar-root-20261003/full/`). The conditional
  scalar-root rule added `prep_compound_page`: +0 compiled, +1 admitted
  against `results/r-scalar-root-20261003/control-two/`. A concurrent
  callback-table fix independently admitted `memfd_check_seals_mmap`.
- Earlier oracle sequence: BTF normalization exposed scalar access; removing a
  zero-size ELF alias exposed a missing BTF extern; bounded asm entry exposed
  unmatched preemption enable. Raw: `results/r-btf-line-run-20261003/`,
  `results/r-entry-asm-20261003/`. Next: typed foreign roots for invalid access.
- Volatile per-CPU lowering cleared 20 forms but 11 selected closures stayed
  blocked (`results/r-percpu64-20261003/`). A real KVM load of the typed
  `USER_PTR_MAX` ksym found no BTF variable (`results/r-runtime-const-20261003/`).
