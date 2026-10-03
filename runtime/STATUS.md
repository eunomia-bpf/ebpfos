# Lane R status

- The L1 API in `runtime/include/ebpfos_runtime.h` registers stable handles,
  admits 1..N-program packages, drains calls, transfers opaque state with a
  schema hash, publishes an epoch, and aborts failed migration. `ebpfosctl`
  controls the root. `replace_at` / `publish-at` accept any increasing epoch.
- Live calls use kernel per-handle epoch leases and immutable role bundles;
  the userspace registry is a control mirror. Admission leases referenced
  state maps. The pinned kernel's stock verifier checks providers.
- `make kvm-test` passed 10/10 on real 4-vCPU KVM after the wider route,
  Ubuntu clang 18.1.3. Raw: `results/kvm-test-20261003T193137Z/`.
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
- Direct routing now carries 64-bit scalars and BTF-typed pointer arguments
  through invocation-scoped kfuncs; full-width output and native fallback
  use the existing non-sleepable L1 route and drain. Pinned kernel objects build.
- Real 4-vCPU KVM: 43 real-argument objects, 11 stock-verifier admissions;
  the strict 43-provider gate fails. The 11 admitted providers pass with ten
  exercised, 699 compiled calls, and identical BusyBox output. Raw:
  `results/r-composed-wide-20261003/{all43-strict,admitted11}/console.log`.
- Generated entries check BTF/source argument counts; the `count` signatures
  differed. Four-vCPU control: `results/r-source-abi-20261003/kvm-control/console.log`.
- Generated wrappers elide unused pointer retrieval. Five-provider, four-vCPU
  KVM: 5 admitted, 4 exercised, 204 compiled calls; `sigaction_compat_abi`
  moved 0 to 13 compiled calls. Raw: `results/r-composed-unused-pointer-20261003/five-gpl/`.
- Source-checked nullable read-only pointers move `rw_verify_area` from 30/7
  compiled/fallback to 37/0 in paired four-vCPU KVM; ten-provider KVM passed
  with nine exercised and 642 calls. Raw: `results/r-null-rw-20261003/`.
- Next: borrowed-pointer writes and pointer-result provenance remain stock-
  verifier rejections; 32 of 43 candidate objects were not admitted.
