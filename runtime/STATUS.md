# Lane R status

- The L1 API in `runtime/include/ebpfos_runtime.h` registers stable handles,
  admits 1..N-program packages, drains calls, transfers opaque state with a
  schema hash, publishes an epoch, and aborts failed migration. `ebpfosctl`
  controls the root. `replace_at` / `publish-at` accept any increasing epoch.
- Live calls use kernel per-handle epoch leases and immutable role bundles;
  the userspace registry is a control mirror. Admission leases referenced
  state maps. The pinned kernel's stock verifier checks providers.
- `make kvm-test` passed 10/10 on real 4-vCPU KVM with the word-array
  copy-in route kernel, Ubuntu clang 18.1.3. Raw:
  `results/kvm-test-20261003T230029Z/`.
- The stateful toy oracle uses `ebpfos_runtime_replace` with real kernel
  admission, gate and publish ioctls. Two continuous loops completed 3,468
  and 3,297 calls through V1 to V2. V3 import faulted, both abort hooks ran,
  V2 remained live, and final counters matched with zero mixed or lost calls.
  Raw: `results/kvm-test-20261002T204038Z/component-replace/console.log`.
- Direct routing now carries 64-bit scalars and BTF-typed pointer arguments
  through invocation-scoped kfuncs; full-width output and native fallback
  use the existing non-sleepable L1 route and drain. Pinned kernel objects build.
- Unused pointer retrieval is elided; nullable read-only pointers keep source
  null checks. Raw: `results/r-composed-unused-pointer-20261003/five-gpl/`
  and `results/r-null-rw-20261003/`.
- Complete write-only struct and scalar outputs stage BPF stack words and
  commit on success. Four-vCPU run: 12 admitted, 11 exercised, 270 calls,
  identical BusyBox output; scalar output added 4.
  Raw: `results/r-scalar-output-20261003/{one,twelve}/console.log`.
- Source-checked pointer identity results now return via a generated kfunc
  whose L1 handler compares the value with the original argument. Four-vCPU
  KVM: 13/13 admitted, 12 exercised, 1,167 compiled calls, zero fallbacks,
  identical BusyBox output; `exact_match` added one compiled call. Raw:
  `results/r-pointer-identity-20261003/{fresh-char,thirteen}/console.log`.
- The canonical route image has 93/101 matching BTF signatures. Fixed
  16–32-byte word-array copy-in moved admission from 19 to 20/101; 18
  providers were exercised, 450 compiled calls, zero fallbacks, identical
  BusyBox output in four-vCPU KVM. `fast_mix` ran two compiled calls.
  Raw: `results/r-word-array-route-20261003/twenty-exercised/console.log`.
- The frozen route cohort census was 260 compiled / 101 verified (+0/+0
  from this route-only step); newer M2 rounds have their own set results.
  Next: other borrowed-pointer writes and unsupported source ABIs.
